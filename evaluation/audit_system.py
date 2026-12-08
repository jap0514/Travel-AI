"""Collect environment and service health evidence for the first-week audit."""

from __future__ import annotations

import json
import os
import socket
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib import error, request


EVALUATION_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = EVALUATION_ROOT.parent
PYTHON_ENV = PROJECT_ROOT / "Travel_python" / "travel_ai_python" / ".env"
JAVA_ENV = PROJECT_ROOT / "Travel" / "AI_travel" / ".env"


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def http_check(
    name: str,
    url: str,
    timeout: float = 4.0,
    display_target: str | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        with request.urlopen(url, timeout=timeout) as response:
            body = response.read(512).decode("utf-8", errors="replace")
            return {
                "name": name,
                "target": display_target or url,
                "status": "up",
                "http_status": response.status,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "detail": body[:120].replace("\n", " "),
            }
    except error.HTTPError as exc:
        return {
            "name": name,
            "target": display_target or url,
            "status": "http_error",
            "http_status": exc.code,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "detail": str(exc.reason),
        }
    except Exception as exc:
        return {
            "name": name,
            "target": display_target or url,
            "status": "down",
            "http_status": "",
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "detail": str(exc),
        }


def tcp_check(
    name: str,
    host: str,
    port: int,
    timeout: float = 1.5,
    display_target: str | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            status = "up"
            detail = ""
    except OSError as exc:
        status = "down"
        detail = str(exc)
    return {
        "name": name,
        "target": display_target or f"{host}:{port}",
        "status": status,
        "http_status": "",
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "detail": detail,
    }


def get_json(url: str, timeout: float = 15.0) -> tuple[int, Any]:
    with request.urlopen(url, timeout=timeout) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def build_checks() -> list[dict[str, Any]]:
    python_env = load_env(PYTHON_ENV)
    java_env = load_env(JAVA_ENV)
    qdrant_host = python_env.get("QDRANT_HOST", os.getenv("QDRANT_HOST", "localhost"))
    qdrant_port = int(python_env.get("QDRANT_PORT", os.getenv("QDRANT_PORT", "6333")))
    rocketmq = python_env.get("ROCKETMQ_NAMESRV", "localhost:9876")
    rocketmq_host, rocketmq_port = rocketmq.rsplit(":", 1)

    checks = [
        http_check("Java health", "http://127.0.0.1:9999/actuator/health"),
        http_check("Java OpenAPI", "http://127.0.0.1:9999/v3/api-docs"),
        http_check("Python API docs", "http://127.0.0.1:8000/docs"),
        http_check("Python readiness", "http://127.0.0.1:8000/health/ready"),
        http_check("Elasticsearch", "http://127.0.0.1:9200"),
        http_check(
            "Qdrant",
            f"http://{qdrant_host}:{qdrant_port}/collections",
            display_target="configured Qdrant endpoint",
        ),
        http_check("Ollama", "http://127.0.0.1:11434/api/tags"),
        tcp_check(
            "MySQL",
            java_env.get("MYSQL_HOST", os.getenv("MYSQL_HOST", "localhost")),
            int(java_env.get("MYSQL_PORT", os.getenv("MYSQL_PORT", "3306"))),
            display_target="configured MySQL endpoint",
        ),
        tcp_check(
            "Redis",
            java_env.get("REDIS_HOST", os.getenv("REDIS_HOST", "localhost")),
            int(java_env.get("REDIS_PORT", os.getenv("REDIS_PORT", "6379"))),
            display_target="configured Redis endpoint",
        ),
        tcp_check(
            "RocketMQ NameServer",
            rocketmq_host,
            int(rocketmq_port),
            display_target="configured RocketMQ endpoint",
        ),
    ]
    return checks


def functional_checks(checks: list[dict[str, Any]]) -> list[dict[str, str]]:
    health_by_name = {item["name"]: item for item in checks}
    java_up = health_by_name["Java health"]["status"] == "up"
    python_up = health_by_name["Python API docs"]["status"] == "up"

    results = [
        {
            "name": "登录",
            "status": "manual_required",
            "detail": "自动化需要有效微信登录 code，本次未使用真实微信凭据。",
        },
        {
            "name": "AI 聊天与行程生成",
            "status": "covered_by_baseline" if python_up else "blocked",
            "detail": "Python API 在线；完整规划 smoke 见 issue_iss013_probe.csv。",
        },
    ]

    if java_up:
        try:
            status, payload = get_json(
                "http://127.0.0.1:9999/hotel/hotelInfo/getHotelByCity?city=%E5%B9%BF%E5%B7%9E"
            )
            data = payload.get("data") or {}
            results.append({
                "name": "酒店查询",
                "status": "passed" if status == 200 and payload.get("code") == 200 else "failed",
                "detail": (
                    f"HTTP {status}, total={data.get('total')}, "
                    f"returned={len(data.get('hotels') or [])}"
                ),
            })
        except Exception as exc:
            results.append({
                "name": "酒店查询",
                "status": "failed",
                "detail": str(exc),
            })

        try:
            status, payload = get_json("http://127.0.0.1:9999/statistics/destinations?days=30")
            code = payload.get("code")
            if code == 401:
                check_status = "auth_required"
                detail = f"HTTP {status}, code={code}, 未登录时受保护符合预期"
            elif code == 200:
                check_status = "passed"
                detail = f"HTTP {status}, code={code}"
            else:
                check_status = "failed"
                detail = f"HTTP {status}, code={code}"
            results.append({
                "name": "统计查询",
                "status": check_status,
                "detail": detail,
            })
        except Exception as exc:
            results.append({
                "name": "统计查询",
                "status": "failed",
                "detail": str(exc),
            })
    else:
        results.extend([
            {"name": "酒店查询", "status": "blocked", "detail": "Java 未启动"},
            {"name": "统计查询", "status": "blocked", "detail": "Java 未启动"},
        ])

    results.extend([
        {
            "name": "下单",
            "status": "auth_required",
            "detail": "需要登录 token 和有效房型数据，未自动提交订单。",
        },
        {
            "name": "历史记录",
            "status": "auth_required",
            "detail": "需要登录 token 和已有用户会话。",
        },
    ])
    return results


def write_report(
    checks: list[dict[str, Any]],
    functions: list[dict[str, str]],
    output: Path,
) -> None:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    up_count = sum(1 for item in checks if item["status"] == "up")
    blocked = [item for item in checks if item["status"] != "up"]

    lines = [
        "# v0 系统审计",
        "",
        f"- 生成时间：`{now}`",
        f"- 服务检查：`{up_count}/{len(checks)}` 可用",
        "",
        "## 环境与依赖",
        "",
        "| 检查项 | 目标 | 状态 | 延迟(ms) | 证据 |",
        "|---|---|---:|---:|---|",
    ]
    for item in checks:
        detail = str(item["detail"]).replace("|", "\\|")[:160]
        lines.append(
            f"| {item['name']} | `{item['target']}` | {item['status']} | "
            f"{item['latency_ms']} | {detail} |"
        )

    lines.extend([
        "",
        "## 功能链路",
        "",
        "| 功能 | 状态 | 说明 |",
        "|---|---|---|",
    ])
    for item in functions:
        lines.append(
            f"| {item['name']} | {item['status']} | {item['detail'].replace('|', '\\|')} |"
        )
    lines.extend([
        "",
        "## 阻塞清单",
        "",
    ])
    if blocked:
        for item in blocked:
            lines.append(f"- `{item['name']}`：`{item['status']}`，{item['detail'] or '无详细错误'}")
    else:
        lines.append("- 当前未发现环境级阻塞。")

    lines.extend([
        "",
        "## 审计结论",
        "",
        "- 上述状态是脚本运行时的真实结果，不代表代码逻辑已经通过端到端验收。",
        "- 基础依赖未恢复时，不能把 API 调用失败归因于模型、RAG 或 Agent。",
        "- 依赖恢复后应重新运行本脚本和 `runner.py`，覆盖本报告中的 blocked 项。",
        "",
    ])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    checks = build_checks()
    functions = functional_checks(checks)
    output = EVALUATION_ROOT / "reports" / "system_audit.md"
    write_report(checks, functions, output)
    print(json.dumps({"checks": checks, "functions": functions}, ensure_ascii=False, indent=2))
    print(f"\nWrote report to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
