"""TBL345 Deneysel Performans ve Olceklenebilirlik Benchmark Paketi."""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

ROOT_DIR = Path(__file__).resolve().parent.parent
BENCH_DATA_DIR = ROOT_DIR / "sample_data" / "benchmarks"
RESULTS_DIR = ROOT_DIR / "benchmarks" / "results"


def _collect_docker_stats() -> dict[str, Any]:
    """Docker kurulu ortamda calisan api konteynerlerinin CPU/RAM kullanimini okur."""
    try:
        out = subprocess.check_output(
            ["docker", "stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}"],
            text=True,
            timeout=10,
        )
    except Exception:
        return {"available": False, "containers": []}

    containers = []
    for line in out.strip().splitlines():
        parts = line.split("|")
        if len(parts) == 3:
            containers.append(
                {"name": parts[0].strip(), "cpu": parts[1].strip(), "mem": parts[2].strip()}
            )
    return {"available": True, "containers": containers}


async def _upload_once(
    client: httpx.AsyncClient,
    base_url: str,
    token: str,
    csv_path: Path,
    title: str,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        data_bytes = csv_path.read_bytes()
        resp = await client.post(
            f"{base_url}/api/flights/upload",
            headers={"Authorization": f"Bearer {token}"},
            data={"title": title},
            files={"file": (csv_path.name, data_bytes, "text/csv")},
            timeout=120.0,
        )
        e2e_ms = (time.perf_counter() - t0) * 1000.0
        worker = resp.headers.get("X-Worker-Container", "unknown")
        if resp.status_code in (200, 201):
            payload = resp.json()
            flight_id = payload.get("id")
            server_ms = float(payload.get("processing_time_ms", e2e_ms))
            row_count = int(payload.get("row_count", 0))
            if flight_id is not None:
                try:
                    await client.delete(
                        f"{base_url}/api/flights/{flight_id}",
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=15.0,
                    )
                except Exception:
                    pass
            return {
                "ok": True,
                "e2e_ms": e2e_ms,
                "server_ms": server_ms,
                "row_count": row_count,
                "worker": worker,
            }
        return {"ok": False, "e2e_ms": e2e_ms, "server_ms": 0.0, "row_count": 0, "worker": worker}
    except Exception:
        return {
            "ok": False,
            "e2e_ms": (time.perf_counter() - t0) * 1000.0,
            "server_ms": 0.0,
            "row_count": 0,
            "worker": "error",
        }


async def _get_demo_token(client: httpx.AsyncClient, base_url: str) -> str:
    resp = await client.post(f"{base_url}/api/auth/demo", timeout=30.0)
    resp.raise_for_status()
    return str(resp.json()["access_token"])


async def run_experiment_1(
    client: httpx.AsyncClient,
    base_url: str,
    token: str,
    runs: int,
) -> list[dict[str, Any]]:
    """Deney 1: Farkli CSV satir sayilarinda islem suresi ve verimlilik olcumu."""
    files = [
        BENCH_DATA_DIR / "bench_1000.csv",
        BENCH_DATA_DIR / "bench_5000.csv",
        BENCH_DATA_DIR / "bench_10000.csv",
        BENCH_DATA_DIR / "bench_50000.csv",
        BENCH_DATA_DIR / "bench_100000.csv",
    ]
    results: list[dict[str, Any]] = []
    for path in files:
        if not path.exists():
            continue
        e2e_list: list[float] = []
        srv_list: list[float] = []
        ok_rows: int = 0
        errors = 0
        for r in range(runs):
            res = await _upload_once(client, base_url, token, path, f"bench_{path.stem}_{r}")
            if res["ok"]:
                e2e_list.append(res["e2e_ms"])
                srv_list.append(res["server_ms"])
                ok_rows = res["row_count"]
            else:
                errors += 1

        avg_e2e = float(np.mean(e2e_list)) if e2e_list else 0.0
        avg_srv = float(np.mean(srv_list)) if srv_list else 0.0
        throughput = (ok_rows / (avg_srv / 1000.0)) if avg_srv > 0 else 0.0
        err_rate = (errors / runs) * 100.0

        row = {
            "dataset": path.name,
            "rows": ok_rows,
            "avg_e2e_ms": round(avg_e2e, 2),
            "avg_server_ms": round(avg_srv, 2),
            "throughput_rows_per_s": round(throughput, 1),
            "error_rate_pct": round(err_rate, 2),
        }
        results.append(row)
        print(
            f"[Deney 1] {path.name}: {ok_rows} satir | E2E={avg_e2e:.1f} ms | "
            f"Sunucu={avg_srv:.1f} ms | Hiz={throughput:.0f} satir/sn"
        )
    return results


async def run_experiment_2(
    client: httpx.AsyncClient,
    base_url: str,
    token: str,
    concurrencies: list[int],
    collect_docker: bool,
) -> list[dict[str, Any]]:
    """Deney 2: Eszamanli paralel istemci yukunde gecikme, RPS ve konteyner dagilimi."""
    csv_path = BENCH_DATA_DIR / "bench_10000.csv"
    if not csv_path.exists():
        csv_path = BENCH_DATA_DIR / "bench_1000.csv"

    results: list[dict[str, Any]] = []
    for conc in concurrencies:
        total_reqs = max(conc * 2, 6)
        sem = asyncio.Semaphore(conc)

        async def _worker(idx: int) -> dict[str, Any]:
            async with sem:
                return await _upload_once(client, base_url, token, csv_path, f"load_c{conc}_{idx}")

        t_wall0 = time.perf_counter()
        outcomes = await asyncio.gather(*[_worker(i) for i in range(total_reqs)])
        wall_s = max(time.perf_counter() - t_wall0, 1e-4)

        docker_snap = _collect_docker_stats() if collect_docker else {"available": False, "containers": []}
        latencies = [o["e2e_ms"] for o in outcomes if o["ok"]]
        errors = sum(1 for o in outcomes if not o["ok"])
        workers = Counter(o["worker"] for o in outcomes if o["ok"])

        avg_lat = float(np.mean(latencies)) if latencies else 0.0
        p95_lat = float(np.percentile(latencies, 95)) if latencies else 0.0
        rps = len(latencies) / wall_s
        err_rate = (errors / total_reqs) * 100.0

        row = {
            "concurrency": conc,
            "total_requests": total_reqs,
            "avg_latency_ms": round(avg_lat, 2),
            "p95_latency_ms": round(p95_lat, 2),
            "rps": round(rps, 2),
            "error_rate_pct": round(err_rate, 2),
            "unique_containers": len(workers),
            "container_distribution": dict(workers),
            "docker_stats": docker_snap,
        }
        results.append(row)
        print(
            f"[Deney 2] Eszamanlilik={conc}: Ort={avg_lat:.1f} ms | P95={p95_lat:.1f} ms | "
            f"RPS={rps:.2f} | Hata={err_rate:.1f}% | Node={dict(workers)}"
        )
    return results


def _plot_experiment_1(exp1: list[dict[str, Any]], out_path: Path, label: str) -> None:
    if not exp1:
        return
    rows = [r["rows"] for r in exp1]
    e2e = [r["avg_e2e_ms"] for r in exp1]
    srv = [r["avg_server_ms"] for r in exp1]
    thr = [r["throughput_rows_per_s"] for r in exp1]
    x_labels = [f"{r:,}".replace(",", ".") for r in rows]
    x = np.arange(len(rows))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
    fig.suptitle(
        f"Deney 1: CSV Satır Sayısına Göre İşleme Performansı ({label})",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )

    width = 0.36
    b1 = ax1.bar(x - width / 2, e2e, width, label="Uçtan Uca Süre (ms)", color="#0284c7")
    b2 = ax1.bar(x + width / 2, srv, width, label="Sunucu Analiz Süresi (ms)", color="#10b981")
    ax1.set_title("İşlem Süresi Karşılaştırması", fontsize=11)
    ax1.set_xlabel("Telemetri Satır Sayısı")
    ax1.set_ylabel("Süre (ms)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(x_labels)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.annotate(
            f"{h:.0f}",
            xy=(bar.get_x() + bar.get_width() / 2, h),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )

    ax2.plot(x, thr, marker="o", linewidth=2.5, markersize=8, color="#6366f1", label="Verimlilik (satır/sn)")
    ax2.set_title("İşleme Verimliliği (Throughput)", fontsize=11)
    ax2.set_xlabel("Telemetri Satır Sayısı")
    ax2.set_ylabel("İşlenen Satır / Saniye")
    ax2.set_xticks(x)
    ax2.set_xticklabels(x_labels)
    ax2.grid(True, linestyle="--", alpha=0.4)
    for xi, val in zip(x, thr):
        ax2.annotate(
            f"{val:,.0f}".replace(",", "."),
            xy=(xi, val),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )
    ax2.legend()

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def _plot_experiment_2(exp2: list[dict[str, Any]], out_path: Path, label: str) -> None:
    if not exp2:
        return
    concs = [r["concurrency"] for r in exp2]
    avg_lat = [r["avg_latency_ms"] for r in exp2]
    p95_lat = [r["p95_latency_ms"] for r in exp2]
    rps = [r["rps"] for r in exp2]
    err = [r["error_rate_pct"] for r in exp2]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
    fig.suptitle(
        f"Deney 2: Eşzamanlı Yük Altında Gecikme ve İstek Kapasitesi ({label})",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )

    ax1.plot(concs, avg_lat, marker="o", linewidth=2.3, color="#0284c7", label="Ortalama Gecikme (ms)")
    ax1.plot(concs, p95_lat, marker="s", linewidth=2.3, linestyle="--", color="#f59e0b", label="P95 Gecikme (ms)")
    ax1.set_title("Eşzamanlı İsteklere Göre Yanıt Süresi", fontsize=11)
    ax1.set_xlabel("Eşzamanlı İstemci Sayısı")
    ax1.set_ylabel("Gecikme (ms)")
    ax1.set_xticks(concs)
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    ax2.bar(concs, rps, width=max(0.6, (max(concs) - min(concs)) * 0.12 if len(concs) > 1 else 0.8), color="#10b981", label="Saniyedeki İstek (RPS)")
    ax2.set_title("Sistem Kapasitesi (RPS) ve Hata Oranı", fontsize=11)
    ax2.set_xlabel("Eşzamanlı İstemci Sayısı")
    ax2.set_ylabel("İstek / Saniye (RPS)")
    ax2.set_xticks(concs)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    ax2_r = ax2.twinx()
    ax2_r.plot(concs, err, marker="^", color="#e11d48", linewidth=2, label="Hata Oranı (%)")
    ax2_r.set_ylabel("Hata Oranı (%)", color="#e11d48")
    ax2_r.set_ylim(-1, max(10, max(err) + 5))

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_r.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

    plt.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def merge_replica_benchmarks(merge_dir: Path) -> None:
    """Birden fazla benchmark_*.json dosyasini yatay olcekleme grafiginde birlestirir."""
    json_files = sorted(merge_dir.glob("benchmark_*.json"))
    if not json_files:
        print("Birlestirilecek benchmark_*.json dosyasi bulunamadi.")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
    fig.suptitle(
        "Deney 3: Yatay Konteyner Ölçekleme Karşılaştırması (1 vs 2 vs 4 API Replikası)",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )

    for jf in json_files:
        data = json.loads(jf.read_text(encoding="utf-8"))
        lbl = data.get("label", jf.stem)
        exp2 = data.get("experiment_2", [])
        if not exp2:
            continue
        concs = [r["concurrency"] for r in exp2]
        avg_lat = [r["avg_latency_ms"] for r in exp2]
        rps = [r["rps"] for r in exp2]
        ax1.plot(concs, avg_lat, marker="o", linewidth=2.2, label=lbl)
        ax2.plot(concs, rps, marker="s", linewidth=2.2, label=lbl)

    ax1.set_title("Ortalama Gecikme (ms)", fontsize=11)
    ax1.set_xlabel("Eşzamanlı İstemci")
    ax1.set_ylabel("Gecikme (ms)")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    ax2.set_title("Toplam İstek Kapasitesi (RPS)", fontsize=11)
    ax2.set_xlabel("Eşzamanlı İstemci")
    ax2.set_ylabel("İstek / Saniye (RPS)")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()

    out_png = merge_dir / "deney3_konteyner_olcekleme.png"
    plt.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Olcekleme karsilastirma grafigi uretildi: {out_png}")


def _write_csv_and_markdown(
    exp1: list[dict[str, Any]],
    exp2: list[dict[str, Any]],
    label: str,
) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with open(RESULTS_DIR / "deney1_veri_boyutu.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["dataset", "rows", "avg_e2e_ms", "avg_server_ms", "throughput_rows_per_s", "error_rate_pct"],
        )
        w.writeheader()
        w.writerows(exp1)

    with open(RESULTS_DIR / "deney2_eszamanli_yuk.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["concurrency", "total_requests", "avg_latency_ms", "p95_latency_ms", "rps", "error_rate_pct", "unique_containers"],
        )
        w.writeheader()
        for r in exp2:
            w.writerow({k: r[k] for k in w.fieldnames})

    md_lines = [
        f"# Deneysel Sonuçlar Özeti ({label})\n",
        "## Deney 1: CSV Satır Sayısına Göre Performans\n",
        "| Veri Seti | Satır | Uçtan Uca Süre (ms) | Sunucu Analiz Süresi (ms) | Verimlilik (satır/sn) | Hata (%) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in exp1:
        md_lines.append(
            f"| {r['dataset']} | {r['rows']} | {r['avg_e2e_ms']} | {r['avg_server_ms']} | {r['throughput_rows_per_s']} | {r['error_rate_pct']} |"
        )

    md_lines.extend(
        [
            "\n## Deney 2: Eşzamanlı Yük Testi (10.000 Satır CSV)\n",
            "| Eşzamanlılık | Toplam İstek | Ort. Gecikme (ms) | P95 Gecikme (ms) | RPS | Hata (%) | Konteyner Dağılımı |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
    )
    for r in exp2:
        md_lines.append(
            f"| {r['concurrency']} | {r['total_requests']} | {r['avg_latency_ms']} | {r['p95_latency_ms']} | {r['rps']} | {r['error_rate_pct']} | `{r['container_distribution']}` |"
        )

    (RESULTS_DIR / "DENEYSEL_SONUCLAR_OZET.md").write_text("\n".join(md_lines), encoding="utf-8")


async def main_async(args: argparse.Namespace) -> None:
    if args.merge_dir:
        merge_replica_benchmarks(Path(args.merge_dir))
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    concs = [int(x.strip()) for x in args.concurrencies.split(",") if x.strip()]

    async with httpx.AsyncClient() as client:
        token = await _get_demo_token(client, args.base_url.rstrip("/"))
        exp1 = await run_experiment_1(client, args.base_url.rstrip("/"), token, args.runs)
        exp2 = await run_experiment_2(
            client, args.base_url.rstrip("/"), token, concs, args.collect_docker_stats
        )

    payload = {
        "label": args.label,
        "base_url": args.base_url,
        "experiment_1": exp1,
        "experiment_2": exp2,
    }
    (RESULTS_DIR / f"benchmark_{args.label}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_csv_and_markdown(exp1, exp2, args.label)
    _plot_experiment_1(exp1, RESULTS_DIR / "deney1_veri_boyutu_performans.png", args.label)
    _plot_experiment_2(exp2, RESULTS_DIR / "deney2_eszamanli_yuk.png", args.label)
    print(f"\n[TAMAMLANDI] Tum deney sonuclari ve grafikler kaydedildi: {RESULTS_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser(description="TBL345 Telemetri Portali Benchmark Araci")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="Hedef API veya Nginx URL'si")
    parser.add_argument("--label", default="local", help="Deney etiketi (orn: azure_2_replicas)")
    parser.add_argument("--runs", type=int, default=2, help="Deney 1 tekrar sayisi")
    parser.add_argument("--concurrencies", default="1,5,10", help="Virgul ile ayrilmis eszamanlilik seviyeleri")
    parser.add_argument("--collect-docker-stats", action="store_true", help="Docker CPU/RAM istatistiklerini topla")
    parser.add_argument("--merge-dir", default="", help="Birden fazla benchmark_*.json dosyasini birlestir")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
