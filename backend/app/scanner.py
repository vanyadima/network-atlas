"""ARP-сканер: берёт задания из БД. Видит только свой L2-сегмент."""
import ipaddress, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from sqlalchemy import select, update
from .db import Session
from .models import Device, DeviceType, Interface, ScanJob, ScanResult, Subnet

NAME = os.getenv("SCANNER_NAME", "local")

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def probe(ip: str):
    """Возвращает MAC или None. RuntimeError, если адрес нельзя проверить."""
    route = subprocess.run(["ip", "-o", "route", "get", ip], capture_output=True, text=True).stdout
    if route.startswith("local"):
        return None  # адрес самого сканера
    dev = re.search(r" dev (\S+)", route)
    if not dev or " via " in route:
        raise RuntimeError("Подсеть недоступна напрямую: нужен сканер в этом сегменте")
    r = subprocess.run(["arping", "-f", "-c", "2", "-w", "2", "-I", dev[1], ip], capture_output=True, text=True)
    if r.returncode > 1:
        raise RuntimeError("Ошибка arping: " + r.stderr.strip()[:200])
    mac = re.search(r"\[([0-9A-Fa-f:]{17})\]", r.stdout)
    return mac[1].upper() if mac else None

def register(s, network, ip, mac, seen: set):
    """Сопоставляет ответ с базой. Спорные случаи не меняет, а помечает конфликтом."""
    by_mac = s.scalar(select(Interface).where(Interface.mac == mac))
    by_ip = s.scalars(select(Interface).where(Interface.ip == ip)).all()
    repeated = mac in seen
    seen.add(mac)
    if by_mac:
        other = any(i.device_id != by_mac.device_id for i in by_ip)
        moved = by_mac.ip and by_mac.ip != ip and (repeated or ipaddress.ip_address(by_mac.ip) not in network)
        if other or moved:
            return by_mac.device_id, "conflict"
        by_mac.ip = ip
        return by_mac.device_id, "updated"
    if by_ip:
        if len(by_ip) == 1 and not by_ip[0].mac:
            by_ip[0].mac = mac
            return by_ip[0].device_id, "updated"
        return by_ip[0].device_id, "conflict"
    kind = s.scalar(select(DeviceType.id).where(DeviceType.name == "Компьютер")) or s.scalar(select(DeviceType.id))
    device = Device(name=ip, type_id=kind, interfaces=[Interface(ip=ip, mac=mac)])
    s.add(device)
    s.flush()
    return device.id, "new"

def run(job_id: int):
    with Session() as s:
        job = s.get(ScanJob, job_id)
        network = ipaddress.ip_network(s.get(Subnet, job.subnet_id).cidr)
        hosts = [str(h) for h in network.hosts()]
        job.status, job.total, job.started_at = "running", len(hosts), now()
        s.commit()
        seen, errors = set(), set()
        pool = ThreadPoolExecutor(64)
        try:
            tasks = {pool.submit(probe, ip): ip for ip in hosts}
            for task in as_completed(tasks):
                ip = tasks[task]
                job.checked += 1
                try:
                    mac = task.result()
                except Exception as e:
                    errors.add(str(e))
                    if job.checked >= 20 and not job.found:
                        break  # ошибка общая для всей подсети
                    continue
                if mac:
                    device_id, outcome = register(s, network, ip, mac, seen)
                    if outcome == "conflict":  # старые такие же конфликты закрываются
                        s.execute(update(ScanResult).where(ScanResult.ip == ip, ScanResult.mac == mac,
                                  ScanResult.outcome == "conflict").values(outcome="resolved"))
                    s.add(ScanResult(job_id=job.id, device_id=device_id, ip=ip, mac=mac, outcome=outcome, seen_at=now()))
                    job.found += 1
                if mac or job.checked % 16 == 0:
                    s.commit()
        finally:
            pool.shutdown(cancel_futures=True)
        job.status, job.error, job.finished_at = "error" if errors else "done", "; ".join(sorted(errors))[:1000], now()
        s.commit()

def fail(where, message):
    with Session() as s:
        ids = select(Subnet.id).where(Subnet.scanner == NAME)
        s.execute(update(ScanJob).where(ScanJob.subnet_id.in_(ids), where)
                  .values(status="error", error=message, finished_at=now()))
        s.commit()

def main():
    fail(ScanJob.status == "running", "Сканер был перезапущен")
    while True:
        with Session() as s:
            job_id = s.scalar(select(ScanJob.id).join(Subnet, Subnet.id == ScanJob.subnet_id)
                              .where(ScanJob.status == "queued", Subnet.scanner == NAME).order_by(ScanJob.id))
        if not job_id:
            time.sleep(2)
            continue
        try:
            run(job_id)
        except Exception as e:
            print(f"scan {job_id}: {e!r}", flush=True)
            fail(ScanJob.id == job_id, "Сбой сканирования, подробности в логах контейнера scanner")

if __name__ == "__main__":
    main()
