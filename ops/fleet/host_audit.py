"""Read-only check of the Production host for signs of intrusion.

This repository and its Actions logs are public, so the report is encrypted on
the server and only ciphertext is printed. RECIPIENT is a public certificate;
its private key never enters the repository. If the key is lost, replace the
certificate. Nothing on the host is changed, started or stopped.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys

RECIPIENT = """\
-----BEGIN CERTIFICATE-----
MIIEGzCCAoOgAwIBAgIUdbNgmHNNi2ciqgpa8c/Bv80xpfEwDQYJKoZIhvcNAQEL
BQAwHTEbMBkGA1UEAwwSZmluYW5jZS1ob3N0LWF1ZGl0MB4XDTI2MTIzMTA5NDgy
NloXDTI3MDMwMTA5NDgyNlowHTEbMBkGA1UEAwwSZmluYW5jZS1ob3N0LWF1ZGl0
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAztHb2/BCxDNlwG0litQk
zqFtVDJJ1VF/CvfpyQfwbWYN7Pnj6CiOSOXdAVt5xjZkVj4QsewR4fwBMUfAouXY
wlTG/Q6PmIFlag9z6C3wo1bcPVEk21svXDWozM2P4K8LLDKsEfdXvPjyYQcg4xiQ
Sdd17SNS1zfuJ++MnYeKhMpFHIqrm1ZQBkuofh1qdQ6L+NwpsYED9W2Lu/esyRRJ
nhkCNRY1HCYqv5XIAPvXEhztX9Ejy8b/0ja/UEXctVOmcKeUTJyM3nAeRLsH4h1x
zNxpRp6QKrnrZaEmf1LwUDOXz+YieSP6VaO1IC0KCmnyfC4dbMWh4rYd4nd1LwXt
N0d1k71rm0jlpGmP/Nwt/d5GtHqrr+CtFZdA+KAQg4usKMdcGLzDnrojr7eOgmZp
rUdJIQZiEK2R38iuRVE+6MTk2i6Tg2TqD+9lWFs9j1BLG9VOB/tmz6lsB6HhgeUC
fTwHWPT0i9k/bKeIVfMIn07AAglM/He2s2AR7fidtUk3AgMBAAGjUzBRMB0GA1Ud
DgQWBBRrPp4lKxsPGD7zHGu0sW4pB6gvoTAfBgNVHSMEGDAWgBRrPp4lKxsPGD7z
HGu0sW4pB6gvoTAPBgNVHRMBAf8EBTADAQH/MA0GCSqGSIb3DQEBCwUAA4IBgQDF
ZSug3M/2IYHFMi7JzG5yostzxHTQHhvIFU8nYkDjeFrJoHhzX2n3ng/zBdRq16P3
sUo7kWdK9xP6q/DVuLkDhcK4K/hWll5ngFQrbmrrzq5uO8YctOpGp4+eyZCUAOEZ
hEDC6EqBSJWGnDtTVD0GJwlmJrS6tdVNVSL9iTnzkqUGGbHJ3a+BOnRhpQVI1EpY
2R4gTNn9TaxNHhbzg36T3OdMaPPVhLSexrXyTVHOxeBtHo/I0LCCMVc2LagUAfGb
7hbEw7IpHOUKd/1pVoycOkftyvJPNtv7R3NTsiL9GpH4UjxQlpcsrZUprDsSNK4v
RR5TH1U1PCTHa7goNMzWy1km5fhzbXUmcMcyQZHZWfryYzEC7PogSXFapCORyiJI
qG+/vyawTqw6gBuncNvRS8xggmbo/a7vqVz0Jwx2QdLYss1+vxPpNhtfYNR0YWyF
1k0A1Xo51JCp1s9qyvffbGEOGbPNW5CZjFlVGpTGRq8KDOjAMTSsnBYTkrdZsvU=
-----END CERTIFICATE-----
"""
BEACON = "192.121.162.248"
RECENT = "-mtime -70"
PSQL = (
    'docker exec finance-postgres sh -c \'psql -U "${POSTGRES_USER:-finance}"'
    ' -d "${POSTGRES_DB:-finance_db}" -c "%s"\''
)
CHECKS = {
    "containers": "docker ps -a --no-trunc --format "
    "'{{.Names}} | {{.Image}} | {{.Status}} | {{.CreatedAt}} | {{.Ports}}'",
    "stopped_containers": "docker ps -aq -f status=exited -f status=dead -f status=restarting"
    " | xargs -r docker inspect --format"
    " '{{.Name}} {{json .State}} restarts={{.RestartCount}} policy={{.HostConfig.RestartPolicy.Name}}'",
    "openclaw_errors": "for c in $(docker ps -a --format '{{.Names}} {{.Image}}'"
    " | grep -i claw | cut -d' ' -f1); do echo \"## $c\";"
    " docker logs --tail 400 $c 2>&1 | grep -iE 'error|fatal|exit|signal|killed|memory|refus' | tail -15; done",
    "processes": "ps -eo pid,user,lstart,pcpu,comm --sort=-pcpu | head -30",
    "listening": "ss -lntpH",
    "outbound": "ss -ntpH state established | head -40",
    "beacon_in_files": f"grep -rlF {BEACON} /etc /var/spool/cron /var/log /root/.ssh /tmp /var/tmp",
    "cron_files": "ls -la /etc/cron.d /var/spool/cron/crontabs",
    "cron_downloads": "grep -rnE 'curl|wget|base64|/dev/tcp' /etc/crontab /etc/cron.d /etc/cron.hourly"
    " /etc/cron.daily /var/spool/cron | head -20",
    "recent_files": "find /etc/cron* /var/spool/cron /etc/systemd/system /etc/ld.so.preload /etc/passwd"
    f" /root/.ssh /home/*/.ssh /tmp /var/tmp /dev/shm -type f {RECENT} -ls | head -60",
    # Key type and comment only: field 2 is the key itself.
    "ssh_keys": "for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do"
    ' [ -f $f ] && echo "## $f" && awk \'{print $1, (NF > 2 ? $NF : "(no comment)")}\' $f | cut -c1-120; done',
    "login_shells": "grep -vE 'nologin|/bin/false|/bin/sync' /etc/passwd",
    "ssh_logins": "zgrep -h 'Accepted ' /var/log/auth.log* | tail -40",
    "last": "last -n 25",
    "oom": "journalctl -k --since -3d --no-pager | grep -iE 'out of memory|oom-kill' | tail -10",
    "firewall": "ufw status; iptables -S DOCKER-USER",
    "postgres_roles": PSQL
    % "select rolname, rolsuper, rolcanlogin from pg_roles where rolcanlogin",
    "postgres_clients": PSQL
    % "select client_addr, usename, count(*) from pg_stat_activity where client_addr is not null group by 1,2",
    "postgres_functions": PSQL
    % "select p.proname, l.lanname from pg_proc p join pg_language l on l.oid=p.prolang"
    " where p.oid >= 16384 and l.lanname <> 'sql' limit 40".replace("'", "'\\''"),
}
SECRET = re.compile(r"[A-Za-z0-9_\-:+/=.]{32,}")


def run(item: tuple[str, str]) -> str:
    name, script = item
    try:
        result = subprocess.run(
            ["bash", "-c", script],
            capture_output=True,
            timeout=60,
            env={
                "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                "LC_ALL": "C.UTF-8",
            },
        )
        text = (result.stdout + result.stderr).decode(errors="replace")
    except (OSError, subprocess.SubprocessError) as error:
        text = type(error).__name__
    if name == "openclaw_errors":
        text = SECRET.sub("[hidden]", text)
    return f"=== {name}\n{text[:6000]}"


def collect() -> str:
    with ThreadPoolExecutor(max_workers=6) as pool:
        return "\n".join(pool.map(run, CHECKS.items()))


def encrypt(text: str) -> str:
    # The certificate is public; hand it over through an anonymous pipe, no temp file.
    read, write = os.pipe()
    os.write(write, RECIPIENT.encode())
    os.close(write)
    try:
        result = subprocess.run(
            [
                "openssl",
                "cms",
                "-encrypt",
                "-aes256",
                "-binary",
                "-outform",
                "PEM",
                f"/dev/fd/{read}",
            ],
            input=text.encode(),
            capture_output=True,
            pass_fds=(read,),
            timeout=60,
            check=True,
        )
    finally:
        os.close(read)
    return result.stdout.decode()


def main() -> None:
    if os.getuid() != 0:
        os.execvp(
            "sudo",
            ["sudo", "-n", "/usr/bin/python3", "-I", str(Path(__file__).resolve())],
        )
    try:
        print(encrypt(collect()))
    except Exception as error:
        # Never let a traceback carry report text into the public log.
        print("audit_failed", type(error).__name__)
        sys.exit(2)


if __name__ == "__main__":
    main()
