"""Exercise isolated stdio clients, incremental indexing and a seven-wave plan.

All inputs and verification results are synthetic. No existing workspace is used.
"""

import asyncio
import contextlib
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

src = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(src))
from pipeline_mcp.catalog import refresh
from pipeline_mcp.workspace import Workspace


def runmaps(folder):
    out = {}
    root = folder / "big"
    for i in range(1200):
        base = root / ("Module" + str(i // 100))
        base.mkdir(exist_ok=True, parents=True)
        code = base / f"Owner{i}.cs"
        code.write_text(
            f"namespace N; partial class Owner{i} {{ public Owner{(i + 1) % 1200} other; void Start(){{}} }}"
        )
        Path(str(code) + ".meta").write_text("guid: " + f"{i + 1:032x}")
        obj = base / f"View{i}.prefab"
        obj.write_text(
            "--- !u!114 &123\n  m_Script: {fileID: 11500000, guid: " + f"{i + 1:032x}" + "}"
        )
        Path(str(obj) + ".meta").write_text("guid: " + f"{i + 1501:032x}")
    w = Workspace(root, folder / "cache")
    a = refresh(w, True)
    assert a["files"] == 4800 and a["relations"] == 2400, a
    b = refresh(w)
    assert b["changed"] == 0
    for i in range(10):
        p = root / "Module0" / f"Owner{i}.cs"
        p.write_text(p.read_text() + " // incremental")
    c = refresh(w)
    assert c["changed"] == 10
    out["synthetic"] = [a, b, c]
    print("big", out["synthetic"], flush=True)
    return out


async def main(folder):
    data = dict(
        steps=[
            dict(
                id=f"t{i}",
                title=f"Case {i}",
                wave=i // 10 + 1,
                checks=[f"check{j}" for j in range(4 if i < 8 else 3)],
            )
            for i in range(65)
        ]
    )
    steps = []
    for a in data["steps"]:
        steps.append(
            dict(
                id=a["id"],
                goal=a["title"],
                checks=a["checks"],
                after=[b["id"] for b in data["steps"] if b["wave"] == a["wave"] - 1],
            )
        )
    root = folder / "controlled"
    root.mkdir()
    (root / "source.py").write_text("def main(): return 42")
    (root / "observed.txt").write_text("synthetic receipt for load verification only")
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-I",
            str(src / "scripts/gamedev_mcp.py"),
            "--root",
            str(root),
            "--cache",
            str(folder / "runtime"),
        ],
    )
    stats = []

    async def call(s, name, **a):
        t = time.perf_counter()
        result = await s.call_tool(name, a)
        stats.append((name, (time.perf_counter() - t) * 1000))
        assert not result.isError, result.content
        return json.loads(result.content[0].text)

    async with contextlib.AsyncExitStack() as stack:
        sessions = []
        for _ in range(6):
            rd, wr = await stack.enter_async_context(stdio_client(params))
            s = await stack.enter_async_context(ClientSession(rd, wr))
            await s.initialize()
            sessions.append(s)

        async def change(s, action, role, t="", rev=0, **kw):
            return await call(
                s,
                "plan_update_step",
                run="cycle",
                role=role,
                request_id=action + "-" + t,
                action=action,
                task=t,
                rev=rev,
                **kw,
            )

        await change(s, "open", "owner", note="load only", steps=steps)

        async def one(s, i):
            for j in range(200):
                if j % 5 == 0:
                    z = await call(s, "repo_map", view="symbols", focus="main")
                    assert z["items"][0]["name"] == "main"
                else:
                    z = await call(s, "plan_get_active", run="cycle")
                    assert z["total"] == sum(x["wave"] == 1 for x in data["steps"])

        await asyncio.gather(*(one(s, i) for i, s in enumerate(sessions)))

        async def operate(s, a):
            k = a["id"]
            await change(s, "begin", "dev", k)
            v = await change(s, "submit", "dev", k, 1, files=["source.py"], note="stable")
            assert v["phase"] == "QA"
            p = [
                dict(id=x, status="PASS", observation="simulated only", files=["observed.txt"])
                for x in a["checks"]
            ]
            q = await change(
                s, "review", "qa", k, 2, observed=v["candidate"], reports=p, note="checked"
            )
            assert q["phase"] == "HOLD"
            await change(s, "accept", "owner", k, 3, observed=v["candidate"], note="test approval")

        for wave in range(1, 8):
            group = [a for a in data["steps"] if a["wave"] == wave]
            win = await call(s, "plan_get_active", run="cycle", limit=30)
            assert [z["task"] for z in win["items"]] == [a["id"] for a in group]
            for i in range(0, len(group), 6):
                await asyncio.gather(
                    *(operate(client, x) for client, x in zip(sessions, group[i : i + 6]))
                )
        assert (await call(s, "plan_get_active", run="cycle"))["total"] == 0
    out = dict(
        clients=6, total=len(stats), steps=len(steps), checks=sum(len(a["checks"]) for a in steps)
    )
    for k in set(z[0] for z in stats):
        ds = sorted(d for name, d in stats if k == name)
        out[k] = dict(count=len(ds), median=statistics.median(ds), p95=ds[int(0.95 * len(ds))])
    print(out, flush=True)
    return out


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        result = runmaps(Path(tmp))
        result["load"] = asyncio.run(main(Path(tmp)))
        print(json.dumps(result, ensure_ascii=True))
