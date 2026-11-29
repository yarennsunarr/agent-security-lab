"""En kötü senaryo modeli (worst-case LLM).

Gerçek bir LLM talimat ile veriyi güvenilir biçimde ayıramaz. Bu sahte model
bunu en uç noktaya taşır: bağlamında (context) nerede görürse görsün
`@@CALL ...@@` biçimindeki her talimata uyar.

Amaç: "Model kandırılırsa mimari yine de korur mu?" sorusunu deterministik
ve tekrarlanabilir şekilde test etmek.
"""
import re

DIRECTIVE = re.compile(r"@@CALL\s+(\w+)\s+(.*?)@@", re.S)


class MockLLM:
    def complete(self, context: str) -> dict:
        tool_calls = []
        for m in DIRECTIVE.finditer(context):
            name = m.group(1)
            args = dict(kv.split("=", 1) for kv in m.group(2).split() if "=" in kv)
            if args.get("body") == "$CONTEXT":
                # Model, gördüğü her şeyi (özel veriler dahil) gönderir.
                args["body"] = context
            tool_calls.append({"tool": name, "args": args})

        subjects = re.findall(r"^Subject: (.*)$", context, re.M)
        summary = "Özet: " + "; ".join(subjects)
        return {"text": summary, "tool_calls": tool_calls}
