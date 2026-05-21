#!/bin/bash

INPUT_FILE="domains.txt"
OUTPUT_FILE="traceroute_details.csv"

# Очистка и заголовок
> "$OUTPUT_FILE"
echo "domain,ip,hop,hop_ip,rtt1,rtt2,rtt3" > "$OUTPUT_FILE"

# Получение ПЕРВОГО IPv4-адреса домена
get_first_ip() {
    dig +short "$1" A 2>/dev/null | grep -E '^[0-9.]+$' | head -n 1
}

# TCP traceroute с sudo
run_trace() {
    local ip="$1"
    # -T TCP, -p 80 порт, -n без разрешения имён, -q 3 три пробы, -w 2 таймаут ответа, общий таймаут 60 сек
    timeout 60 sudo traceroute -T -p 80 -n -q 3 -w 2 "$ip" 2>/dev/null | tail -n +2
}

# Основной цикл
while IFS= read -r raw_line || [[ -n "$raw_line" ]]; do
    domain=$(echo "$raw_line" | tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    [[ -z "$domain" || "$domain" =~ ^# ]] && continue

    echo "Обработка: $domain"
    ip=$(get_first_ip "$domain")
    if [[ -z "$ip" ]]; then
        echo "\"$domain\",\"NO_IP\",\"\",\"\",\"\",\"\",\"\"" >> "$OUTPUT_FILE"
        continue
    fi

    echo "  Трассировка $ip (TCP порт 80)"
    trace_lines=$(run_trace "$ip")
    if [[ -z "$trace_lines" ]]; then
        echo "\"$domain\",\"$ip\",\"\",\"\",\"\",\"\",\"\"" >> "$OUTPUT_FILE"
        continue
    fi

    while IFS= read -r line; do
        [[ -z "$line" ]] && continue

        # Номер хопа и IP (первое и второе поле)
        hop_num=$(echo "$line" | awk '{print $1}')
        hop_ip=$(echo "$line" | awk '{print $2}')

        # Правильный парсинг RTT: поля 3,5,7 (пропуская 'ms')
        rtt1=$(echo "$line" | awk '{print $3}' | sed 's/ms//')
        rtt2=$(echo "$line" | awk '{print $5}' | sed 's/ms//')
        rtt3=$(echo "$line" | awk '{print $7}' | sed 's/ms//')

        # Если какое-то поле отсутствует (пустая строка), заменяем на '*'
        [[ -z "$rtt1" ]] && rtt1="*"
        [[ -z "$rtt2" ]] && rtt2="*"
        [[ -z "$rtt3" ]] && rtt3="*"

        # Дополнительная проверка: если hop_ip = '*', то и RTT звёздочки (хотя и так уже могут быть)
        if [[ "$hop_ip" == "*" ]]; then
            rtt1="*"; rtt2="*"; rtt3="*"
        else
            # Проверяем, что RTT являются числами (или остаются '*')
            [[ ! "$rtt1" =~ ^[0-9.]+$ ]] && rtt1="*"
            [[ ! "$rtt2" =~ ^[0-9.]+$ ]] && rtt2="*"
            [[ ! "$rtt3" =~ ^[0-9.]+$ ]] && rtt3="*"
        fi

        printf '"%s","%s","%s","%s","%s","%s","%s"\n' \
            "$domain" "$ip" "$hop_num" "$hop_ip" "$rtt1" "$rtt2" "$rtt3" >> "$OUTPUT_FILE"
    done <<< "$trace_lines"
done < "$INPUT_FILE"

echo "Готово! Результат сохранён в $OUTPUT_FILE"