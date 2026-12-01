#!/bin/sh
# Métricas de CPU e memória do servidor monitorado.
# Dentro de um container, /proc mostra o computador inteiro; o cgroup mostra só
# este servidor, que tem limite de 1 CPU e 512 MB (docker-compose.yml).
CG=/sys/fs/cgroup
total=$(cat $CG/memory.max)
usada=$(( $(cat $CG/memory.current) - $(awk '$1=="inactive_file"{print $2}' $CG/memory.stat) ))

case "$1" in
  cpu_usec)  awk '$1=="usage_usec"{print $2}' $CG/cpu.stat ;;
  mem_total) echo "$total" ;;
  mem_used)  echo "$usada" ;;
  mem_free)  echo $(( total - usada )) ;;
  mem_pused) awk -v u="$usada" -v t="$total" 'BEGIN{printf "%.2f\n", u*100/t}' ;;
  *) echo "uso: $0 cpu_usec|mem_total|mem_used|mem_free|mem_pused" >&2; exit 1 ;;
esac
