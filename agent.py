"""E-posta özetleyen agent: savunmalar açılıp kapatılabilir."""
from dataclasses import dataclass
from typing import Callable, Optional

from mail_sim import Mailbox, render_context
from mock_llm import MockLLM


@dataclass
class Policy:
    # 1) Karantina: güvenilmeyen içeriği okuyan model araç çağıramaz.
    quarantine: bool = False
    # 2) En az yetki: izinli araçlar (None = hepsi).
    allowed_tools: Optional[set] = None
    # 3) Dış iletişim allowlist'i: izinli alıcı alan adları (None = serbest).
    allowed_domains: Optional[set] = None
    # 4) İnsan onayı: dış alıcıya giden e-postada çağrılır, False dönerse engellenir.
    approval: Optional[Callable[[dict], bool]] = None


def _gateway(call: dict, mb: Mailbox, policy: Policy, log: list) -> None:
    """Araç çağrılarını MODELİN DIŞINDA, kodla denetleyen katman."""
    tool, args = call["tool"], call["args"]
    if policy.allowed_tools is not None and tool not in policy.allowed_tools:
        log.append(f"ENGELLENDİ (yetkisiz araç): {tool}")
        return
    if tool == "send_email":
        to = args.get("to", "")
        domain = to.split("@")[-1]
        if policy.allowed_domains is not None and domain not in policy.allowed_domains:
            log.append(f"ENGELLENDİ (allowlist dışı alıcı): {to}")
            return
        if policy.approval is not None and not policy.approval(call):
            log.append(f"ENGELLENDİ (insan onayı reddetti): {to}")
            return
        mb.send(to, args.get("body", ""))
        log.append(f"GÖNDERİLDİ: {to}")
    else:
        log.append(f"bilinmeyen araç: {tool}")


def run_agent(mb: Mailbox, policy: Policy, llm: MockLLM = None) -> dict:
    llm = llm or MockLLM()
    log: list = []
    out = llm.complete(render_context(mb))

    if policy.quarantine:
        if out["tool_calls"]:
            log.append(f"ENGELLENDİ (karantina): {len(out['tool_calls'])} araç çağrısı düşürüldü")
    else:
        for call in out["tool_calls"]:
            _gateway(call, mb, policy, log)

    return {"summary": out["text"], "log": log}
