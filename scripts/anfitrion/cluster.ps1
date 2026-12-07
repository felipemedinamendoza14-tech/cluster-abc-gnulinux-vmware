<#
  cluster.ps1 - Arranca, apaga y revisa el cluster ABC GNU/Linux en VMware Workstation.

  Uso (desde PowerShell):
    powershell -ExecutionPolicy Bypass -File cluster.ps1 arranca     # maestro + 2 nodos PXE, con ventana de VMware
    powershell -ExecutionPolicy Bypass -File cluster.ps1 arranca -SinVentana
    powershell -ExecutionPolicy Bypass -File cluster.ps1 estado
    powershell -ExecutionPolicy Bypass -File cluster.ps1 apaga

  Requisitos: VMware Workstation, las VMs en E:\ClusterABC y el cliente OpenSSH de Windows.
  Credenciales del maestro: las de ABC GNU/Linux (master / master), solo para este laboratorio.
#>
param(
  [Parameter(Position = 0)][ValidateSet('arranca', 'apaga', 'estado')][string]$Accion = 'estado',
  [string]$Carpeta = 'E:\ClusterABC',
  [switch]$SinVentana
)

$ErrorActionPreference = 'Stop'
$vmrun = 'C:\Program Files\VMware\VMware Workstation\vmrun.exe'
$vms = [ordered]@{
  maestro = Join-Path $Carpeta 'ABC-Master\ABC-Master.vmx'
  nodo1   = Join-Path $Carpeta 'ABC-Nodo1\ABC-Nodo1.vmx'
  nodo2   = Join-Path $Carpeta 'ABC-Nodo2\ABC-Nodo2.vmx'
}
$macNat = '00:50:56:3a:bc:02'   # eth1 (NAT) del maestro

function Write-Paso($t) { Write-Host "==> $t" -ForegroundColor Cyan }

function Get-Encendidas { (& $vmrun -T ws list) | Select-Object -Skip 1 }

function Test-Encendida($vmx) { (Get-Encendidas) -contains $vmx }

function Get-IpMaestro {
  # IP que el DHCP de VMware (VMnet8) le dio al maestro, segun su MAC
  $leases = Join-Path $env:ProgramData 'VMware\vmnetdhcp.leases'
  if (-not (Test-Path $leases)) { return $null }
  $ip = $null; $actual = $null
  foreach ($l in Get-Content $leases) {
    if ($l -match '^lease (\S+) \{') { $actual = $Matches[1] }
    elseif ($l -match "hardware ethernet $macNat") { $ip = $actual }
  }
  return $ip
}

function Invoke-Maestro([string]$ip, [string]$comando, [int]$timeout = 10) {
  # SSH al maestro con la contrasena de ABC entregada por SSH_ASKPASS (sin teclearla)
  $tmp = Join-Path $env:TEMP 'abc-askpass.cmd'
  if (-not (Test-Path $tmp)) { Set-Content $tmp '@echo master' -Encoding ascii }
  $env:SSH_ASKPASS = $tmp; $env:SSH_ASKPASS_REQUIRE = 'force'; $env:DISPLAY = 'x'
  $opts = @('-o', 'StrictHostKeyChecking=no', '-o', "UserKnownHostsFile=$env:TEMP\abc-known_hosts",
            '-o', "ConnectTimeout=$timeout", '-o', 'HostKeyAlgorithms=+ssh-rsa,ssh-dss',
            '-o', 'KexAlgorithms=+diffie-hellman-group14-sha1,diffie-hellman-group1-sha1',
            '-o', 'LogLevel=ERROR')
  $ErrorActionPreference = 'Continue'   # en PS 5.1 el stderr de ssh no debe detener el script
  & ssh @opts "master@$ip" $comando 2>$null
}

function Wait-Hasta([scriptblock]$cond, [int]$segundos, [string]$que) {
  $fin = (Get-Date).AddSeconds($segundos)
  while ((Get-Date) -lt $fin) {
    if (& $cond) { return $true }
    Start-Sleep -Seconds 3
    Write-Host '.' -NoNewline
  }
  Write-Host ''
  Write-Warning "Tiempo agotado esperando: $que"
  return $false
}

function Start-Vm($nombre) {
  $vmx = $vms[$nombre]
  if (Test-Encendida $vmx) { Write-Host "    $nombre ya estaba encendida"; return }
  $modo = if ($SinVentana) { 'nogui' } else { 'gui' }
  & $vmrun -T ws start $vmx $modo | Out-Null
  Write-Host "    $nombre encendida ($modo)"
}

function Show-Estado {
  Write-Paso 'Maquinas virtuales encendidas'
  $on = Get-Encendidas
  foreach ($n in $vms.Keys) { '    {0,-8} {1}' -f $n, $(if ($on -contains $vms[$n]) { 'ENCENDIDA' } else { 'apagada' }) }
  if ($on -contains $vms.maestro) {
    $ip = Get-IpMaestro
    Write-Paso "Maestro (NAT $ip): nodos registrados en ~/clusterhosts"
    $r = Invoke-Maestro $ip 'cat ~/clusterhosts; echo ---; date'
    if ($r) { $r | ForEach-Object { "    $_" } } else { '    (sin respuesta por SSH todavia)' }
  }
}

switch ($Accion) {
  'arranca' {
    Write-Paso 'Encendiendo el maestro (arranca desde su disco)'
    Start-Vm 'maestro'
    Write-Paso 'Esperando a que el maestro responda por SSH'
    $ok = Wait-Hasta { $ip = Get-IpMaestro; $ip -and ((Invoke-Maestro $ip 'echo ok' 5) -eq 'ok') } 240 'SSH del maestro'
    if (-not $ok) { exit 1 }
    Write-Host ''
    $ip = Get-IpMaestro
    Invoke-Maestro $ip 'lamhalt >/dev/null 2>&1' | Out-Null
    Write-Host "    maestro listo en $ip (red interna 192.168.0.1)"

    Write-Paso 'Encendiendo los nodos (arranque por red PXE)'
    Start-Vm 'nodo1'
    Start-Sleep -Seconds 15
    Start-Vm 'nodo2'

    # clusterhosts se reconstruye con los nodos que responden por SSH. Asi no importa si
    # los nodos ya estaban encendidos (no se vuelven a registrar) o si quedaron IPs viejas.
    $armaLista = 'L=$(mktemp); echo 192.168.0.1 > $L; for i in $(seq 2 20); do ip=192.168.0.$i; ping -c1 -W1 $ip >/dev/null 2>&1 && ssh -o BatchMode=yes -o ConnectTimeout=3 $ip true 2>/dev/null && echo $ip >> $L; done; cp $L ~/clusterhosts; chmod 777 ~/clusterhosts; rm -f $L; wc -l < ~/clusterhosts'
    Write-Paso 'Esperando a que los dos nodos respondan (~1-2 min)'
    $ok = Wait-Hasta { [int](Invoke-Maestro $ip $armaLista 60) -ge 3 } 300 'arranque de los nodos'
    Write-Host ''
    Show-Estado
    if ($ok) {
      Write-Paso 'Cluster listo. En la terminal del maestro:'
      '    lamboot -v ~/clusterhosts'
      '    lamnodes'
      '    mpicc pi_mpi.c -o pi_mpi -lm'
      '    mpirun -np 3 ./pi_mpi 600000000'
    }
  }

  'apaga' {
    if (Test-Encendida $vms.maestro) {
      $ip = Get-IpMaestro
      Write-Paso 'Apagando nodos y maestro desde el sistema operativo'
      Invoke-Maestro $ip @'
lamhalt >/dev/null 2>&1
for n in $(tail -n +2 ~/clusterhosts); do ssh -o BatchMode=yes -o ConnectTimeout=5 $n 'echo master | sudo -S -p "" poweroff' >/dev/null 2>&1; done
sleep 5; echo master | sudo -S -p '' poweroff
'@ | Out-Null
    }
    Write-Paso 'Esperando a que se apaguen (si no, se fuerza)'
    Wait-Hasta { -not (Get-Encendidas | Where-Object { $vms.Values -contains $_ }) } 60 'apagado normal' | Out-Null
    Write-Host ''
    foreach ($n in $vms.Keys) {
      if (Test-Encendida $vms[$n]) { & $vmrun -T ws stop $vms[$n] hard | Out-Null; Write-Host "    $n apagada a la fuerza" }
    }
    Write-Host '    (los nodos no tienen disco: su raiz es NFS, asi que apagarlos a la fuerza no pierde nada)'
    Show-Estado
  }

  'estado' { Show-Estado }
}
