import csv
import subprocess
import sys
import socket

DEFAULT_INPUT_FILE = "domains2.txt"
OUTPUT_CSV = "network_python.csv"
MAX_HOPS = 30          # Увеличим до 30, как в ручном тесте
HOP_TIMEOUT = 2        # секунды на ответ
SCRIPT_TIMEOUT = 60    # общий таймаут на traceroute

def resolve_dns(domain: str) -> str | None:
    """Возвращает IPv4-адрес домена или None."""
    try:
        return socket.gethostbyname(domain)
    except socket.gaierror:
        return None

def run_traceroute(ip_address: str) -> str:
    """Запускает TCP SYN traceroute (требует прав root)."""
    cmd = [
        "traceroute",
        "-T",           # TCP SYN
        "-p", "80",     # порт 80 (веб)
        "-n",           # не разрешать имена
        "-m", str(MAX_HOPS),
        "-w", str(HOP_TIMEOUT),
        "-q", "1",      # одна проба на хоп (для скорости)
        ip_address
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=SCRIPT_TIMEOUT,
            check=False
        )
        stdout = result.stdout.strip()
        if not stdout:
            return "TRACEROUTE_NO_OUTPUT"
        # Удаляем первую строку (заголовок "traceroute to ...")
        lines = stdout.splitlines()
        if lines and lines[0].startswith("traceroute to"):
            lines = lines[1:]
        # Склеиваем все строки хопов через "; "
        return "; ".join(line.strip() for line in lines if line.strip())
    except subprocess.TimeoutExpired:
        return "TRACEROUTE_TIMEOUT"
    except Exception as e:
        return f"TRACEROUTE_ERROR: {e}"

def main():

    print("Начинаю обработку...")
    with open(DEFAULT_INPUT_FILE, "r", encoding="utf-8") as infile, \
         open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as outfile:
        writer = csv.writer(outfile, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Domain", "IP_Address", "Traceroute_Result"])

        for line in infile:
            domain = line.strip()
            if not domain or domain.startswith("#"):
                continue
            print(f"Обрабатываю: {domain}")
            ip = resolve_dns(domain)
            if ip is None:
                writer.writerow([domain, "DNS_FAILED", "NO_IP"])
                continue
            print(f"IP: {ip}")
            trace = run_traceroute(ip)
            writer.writerow([domain, ip, trace])
            print(f"Traceroute завершён (первые 100 символов: {trace[:100]}...)")
    print(f"\nГотово. Результаты сохранены в {OUTPUT_CSV}")

if __name__ == "__main__":
    main()