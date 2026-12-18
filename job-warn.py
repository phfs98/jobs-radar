"""Inicia o app de vagas.

  python3 job-warn.py               -> só neste Mac:  http://localhost:8765
  python3 job-warn.py --rede        -> também no iPhone (mesmo Wi-Fi), com senha
  python3 job-warn.py --nova-senha  -> gera uma nova senha para o modo rede
"""
import argparse
import os
import socket
import sys
from pathlib import Path

# Usa automaticamente o ambiente isolado do projeto (.venv), se existir.
_VENV_PY = Path(__file__).resolve().parent / ".venv" / "bin" / "python"
if _VENV_PY.exists() and Path(sys.prefix).resolve() != _VENV_PY.parent.parent.resolve():
    os.execv(str(_VENV_PY), [str(_VENV_PY), *sys.argv])

import uvicorn  # noqa: E402

from app import db, security
from app.main import app, settings

PORT = 8765


def lan_ip() -> str | None:
    """Descobre o IP do Mac na rede local (nenhum dado é enviado: UDP sem envio)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        return None if ip.startswith("127.") else ip
    except OSError:
        return None
    finally:
        s.close()


def main():
    p = argparse.ArgumentParser(description="App de vagas (uso local)")
    p.add_argument("--rede", action="store_true", help="permitir acesso pelo iPhone na mesma rede Wi-Fi")
    p.add_argument("--nova-senha", action="store_true", help="gerar nova senha do modo rede")
    p.add_argument("--porta", type=int, default=PORT)
    args = p.parse_args()

    os.umask(0o077)                    # arquivos novos (banco, diário do SQLite, senha) só para você
    db.init()

    if args.nova_senha:
        print(f"\nNova senha: {security.set_new_password()}\nGuarde num lugar seguro.\n")
        return

    host = "127.0.0.1"
    if args.rede:
        ip = lan_ip()
        if not ip:
            sys.exit("Não encontrei o IP do Mac na rede. Você está conectado ao Wi-Fi?")
        if not security.has_password():
            print(f"\nSenha criada para o modo rede: {security.set_new_password()}")
            print("Ela não será mostrada de novo. Para trocar: python3 job-warn.py --nova-senha\n")
        settings.lan_mode = True
        settings.allowed_hosts = {"localhost", "127.0.0.1", ip}
        host = ip                      # só a interface do Wi-Fi (não VPN, hotspot etc.)
        print(f"No iPhone (mesmo Wi-Fi), abra: http://{ip}:{args.porta}")
        print("Use só na rede da sua casa, nunca em Wi-Fi público.\n")

    print(f"No Mac, abra: http://localhost:{args.porta}\nPara parar: Ctrl+C\n")
    uvicorn.run(app, host=host, port=args.porta, log_level="warning",
                server_header=False, date_header=False, proxy_headers=False)


if __name__ == "__main__":
    main()
