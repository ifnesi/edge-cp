#!/usr/bin/env python3
"""Generates docs/demo-diagram-slim.svg: high-level data flow + HW sizing for the slim deployment
(edge producers -> Confluent Platform on IBM Fusion HCI / OpenShift -> Kafka Connect sink -> watsonx.data).

    python3 docs/demo_diagram.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

import diagrams as d
from diagrams import Svg, CFK, NODE, SR, C3, COMBINED, METRIC, EDGE, TXT, FONT

d.W = 2000
W = d.W

PRODUCER = ("#fdf3d3", "#a8841c")
ROUTE = ("#eef1f5", "#5f6b7a")
CONNECT = ("#f6e8ee", "#7a2048")
WX = ("#e6edfb", "#3d63c9")
STORE = ("#ffffff", "#3d63c9")
GOLD = "#a8841c"
SINK = "#7a2048"
GREY = "#5f6b7a"
HW = "#0b5394"


class DemoSvg(Svg):
    colors = {EDGE, METRIC, GOLD, SINK, GREY}

    def line(self, pts, color, dash=None, sw=2):
        path = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{sw}"{da} '
                          f'marker-end="url(#m{color[1:]})"/>')

    def save(self, path):
        defs = "".join(
            f'<marker id="m{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in self.colors)
        Path(path).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}">'
            f'<title>{escape(self.title)}</title><defs>{defs}</defs>'
            f'<rect width="{W}" height="{self.h}" fill="#ffffff"/>' + "".join(self.parts) + "</svg>")


def build(path):
    s = DemoSvg(1540, "Edge CP slim - data flow and hardware sizing")
    s.text(W / 2, 40, "Edge CP - Slim: edge producers → Confluent Platform (IBM Fusion HCI / OpenShift) → watsonx.data", 25, "bold")
    s.text(W / 2, 68, "CFK 3.4.1 · Confluent Platform 8.4.1 · Control Center 2.7 · ingest 5 MB/s · RF 1 (single broker) · 3-day retention · TLS + authentication on every connection",
           15, color=GREY)

    # ---------------- producers + admin (left)
    s.text(150, 170, "Producers (Avro)", 15, "bold", GREY)
    prod = [("CXEdge_01", 235), ("CXEdge_02", 365), ("CXEdge_N", 525)]
    for name, cy in prod:
        s.box(40, cy - 35, 220, 70, PRODUCER, [(name, 20, "bold")])
    s.text(150, 452, "⋮", 30, "bold", GREY)
    s.box(40, 800, 220, 80, ("#ffffff", GREY), [("Admin / operations", 16, "bold"), ("(browser)", 14, "normal")])

    # ---------------- OpenShift cluster
    s.rect(300, 105, 1220, 965, ("#ffffff", "#24324a"), rx=14, sw=2.5)
    s.text(318, 132, "IBM Fusion HCI · Red Hat OpenShift 4.15 - 4.22 · namespace cp-edge-slim", 16, "bold", "#24324a", anchor="start")

    # Routes (OpenShift router, 443)
    s.text(465, 185, "OpenShift Router (Routes, TLS)", 14, "bold", GREY)
    s.box(360, 220, 210, 80, ROUTE, [("Route sr.<domain>", 15, "bold"), (":443 · HTTPS", 13, "normal"), ("API key (basic auth)", 13, "normal")])
    s.box(360, 465, 210, 110, ROUTE, [("Routes kafka + b0.<domain>", 14, "bold"), (":443 · SASL_SSL (PLAIN)", 13, "normal"),
                                      ("TLS passthrough (SNI)", 13, "normal"), ("alt: LoadBalancer :9092", 12, "normal")])
    s.box(360, 800, 210, 80, ROUTE, [("Route c3.<domain>", 15, "bold"), (":443 · HTTPS", 13, "normal"), ("login", 13, "normal")])

    # Confluent Platform area
    s.rect(610, 150, 890, 905, (NODE[0], NODE[1]), dash="6 4")
    s.text(625, 172, "Confluent Platform (managed by CFK)", 14, "bold", GREY, anchor="start")

    s.box(640, 190, 460, 140, SR, [("Schema Registry", 19, "bold"), ("schemaregistry-0 · SchemaRegistry CR", 13, "normal"),
                                   ("HTTPS 8081 · basic auth (one API key per client)", 13, "normal"), ("", 4, "normal"),
                                   ("1 vCPU (limit 2) · 2 GiB RAM (1 GiB heap) · no PV", 15, "bold")])
    s.box(640, 390, 460, 270, COMBINED, [("Kafka broker + KRaft controller (combined)", 19, "bold"),
                                         ("kafka-0 · KRaftController CR", 13, "normal"),
                                         ("process.roles=broker,controller", 13, "normal"),
                                         ("EXTERNAL 9092 · INTERNAL 9071", 13, "normal"),
                                         ("REPLICATION 9072 · CONTROLLER 9074", 13, "normal"),
                                         ("SASL_SSL (PLAIN) on every listener · ACLs", 13, "normal"),
                                         ("", 4, "normal"),
                                         ("4 vCPU (limit 8) · 16 GiB RAM (6 GiB heap)", 15, "bold"),
                                         ("2.5 TiB block PV, SSD (min 2.1 TiB)", 15, "bold")])
    s.box(640, 725, 460, 230, C3, [("Control Center 2.7 (next-gen)", 19, "bold"),
                                   ("+ Prometheus 9090 (OTLP) + Alertmanager 9093", 13, "normal"),
                                   ("controlcenter-0 · ControlCenter CR", 13, "normal"),
                                   ("HTTPS 9021 · login", 13, "normal"), ("", 4, "normal"),
                                   ("4 vCPU · 8 GiB RAM", 15, "bold"),
                                   ("200 GiB PV, SSD (15-day metrics)", 15, "bold")])
    s.box(1180, 390, 300, 270, CONNECT, [("Kafka Connect (sink)", 19, "bold"),
                                         ("connect-0 · Connect + Connector CRs", 13, "normal"),
                                         ("e.g. Cassandra sink connector", 13, "normal"),
                                         ("REST API HTTPS 8083 · basic auth", 13, "normal"),
                                         ("", 4, "normal"),
                                         ("2 vCPU (limit 4)", 15, "bold"),
                                         ("8 GiB RAM (4 GiB heap)", 15, "bold"),
                                         ("no PV · +1 worker for failover", 13, "normal")])
    s.box(640, 995, 840, 45, CFK, [("CFK operator 3.4.1 (Helm) · reconciles all CRs · 0.1 vCPU (limit 0.5) · 256 MiB (limit 512 MiB)", 14, "bold")])

    # ---------------- watsonx.data (right)
    s.rect(1560, 105, 400, 965, WX, rx=14, sw=2.5)
    s.text(1760, 150, "watsonx.data", 26, "bold", WX[1])
    s.box(1600, 420, 320, 200, STORE, [("Storage / target (TBC)", 18, "bold"),
                                       ("e.g. Apache Cassandra", 14, "normal"),
                                       ("(CQL 9042, TLS + auth)", 13, "normal"),
                                       ("", 4, "normal"),
                                       ("or S3-compatible object storage", 14, "normal"),
                                       ("(Parquet / Iceberg tables)", 13, "normal")])
    s.text(1760, 680, "queried by the watsonx.data engines", 13, italic=True, color=GREY)

    # ---------------- edges
    for _, cy in prod:  # producers -> SR (dashed) and Kafka (solid)
        s.line([(262, cy - 8), (358, 260)], GOLD, "7 5")
        s.line([(262, cy + 8), (358, 520)], GOLD)
    s.line([(262, 840), (358, 840)], GREY, "7 5")

    s.line([(572, 260), (638, 260)], EDGE); s.label(605, 252, "8081", 12)
    s.line([(572, 520), (638, 520)], EDGE); s.label(605, 512, "9092", 12)
    s.line([(572, 840), (638, 840)], EDGE); s.label(605, 832, "9021", 12)

    s.line([(870, 330), (870, 388)], EDGE); s.label(870, 365, "9071 SASL_SSL", 12)       # SR -> Kafka
    s.line([(870, 725), (870, 662)], EDGE); s.label(870, 700, "9071 SASL_SSL", 12)       # C3 -> Kafka
    s.line([(720, 662), (720, 723)], METRIC, "7 5"); s.label(720, 700, "OTLP", 12, METRIC)  # Kafka -> Prometheus
    s.line([(1100, 790), (1140, 790), (1140, 310), (1102, 310)], EDGE); s.label(1140, 360, "8081", 12)  # C3 -> SR
    s.line([(1178, 470), (1102, 470)], EDGE); s.label(1160, 462, "9071", 12)            # Connect -> Kafka
    s.line([(1330, 390), (1330, 280), (1102, 280)], EDGE); s.label(1260, 272, "8081 HTTPS", 12)   # Connect -> SR
    s.line([(1100, 920), (1330, 920), (1330, 662)], EDGE); s.label(1230, 912, "8083 HTTPS", 12)   # C3 -> Connect
    s.line([(1482, 525), (1598, 525)], SINK, sw=2.5); s.label(1540, 510, "CQL 9042", 12, SINK)    # Connect -> target

    # ---------------- legend
    y = 1098
    items = [(GOLD, None, "Kafka protocol (SASL_SSL)"), (GOLD, "7 5", "Schema Registry (HTTPS + API key)"),
             (EDGE, None, "in-cluster (TLS + auth)"), (SINK, None, "sink to target"),
             (METRIC, "7 5", "metrics (OTLP)"), (GREY, "7 5", "admin UI (HTTPS)")]
    x = 40
    for col, dash, lab in items:
        s.line([(x, y), (x + 50, y)], col, dash)
        s.text(x + 60, y + 5, lab, 14, anchor="start")
        x += 70 + len(lab) * 7.6 + 30

    # ---------------- HW table
    ty = 1130
    s.text(40, ty, "Hardware requirements (starting point: 5 MB/s ingest, RF 1, 3-day retention)", 18, "bold", anchor="start")
    cols = [("Component", 40), ("Pods", 500), ("vCPU req / limit", 590), ("Memory", 760), ("JVM heap", 900),
            ("Persistent storage", 1010), ("Notes", 1290)]
    rows = [
        ["Kafka broker + KRaft (combined)", "1", "4 / 8", "16 GiB", "6 GiB", "2.5 TiB block, SSD (min 2.1)", "≈1.2 TiB retained data + headroom; memory request = limit"],
        ["Schema Registry", "1", "1 / 2", "2 GiB", "1 GiB", "-", "schemas are stored in Kafka (_schemas topic)"],
        ["Control Center + Prometheus + Alertmanager", "1", "4 / 4", "8 GiB", "-", "200 GiB SSD", "Confluent guidance (≤100k replicas); 128 GiB in reduced-infrastructure mode"],
        ["Kafka Connect worker (sink)", "1 (+1)", "2 / 4", "8 GiB", "4 GiB", "-", "per worker; tasks.max ≤ topic partitions; plugins baked into the image"],
        ["CFK operator", "1", "0.1 / 0.5", "0.25 / 0.5 GiB", "-", "-", "Helm chart defaults"],
        ["Total (1 Connect worker)", "5", "≈11 / 18.5", "≈34 GiB", "", "≈2.7 TiB", "+ OpenShift system overhead; a 2nd Connect worker adds 2 vCPU / 8 GiB"],
    ]
    rh, y0 = 34, ty + 15
    s.rect(30, y0, 1940, rh, ("#24324a", "#24324a"), rx=4, sw=1)
    for name, cx in cols:
        s.text(cx, y0 + 23, name, 14, "bold", "#ffffff", anchor="start")
    for i, r in enumerate(rows):
        yy = y0 + rh * (i + 1)
        last = i == len(rows) - 1
        s.rect(30, yy, 1940, rh, ("#e8eef8" if last else ("#f6f8fa" if i % 2 == 0 else "#ffffff"), "#d5dbe3"), rx=0, sw=1)
        for (name, cx), val in zip(cols, r):
            s.text(cx, yy + 23, val, 14, "bold" if (last or name in ("vCPU req / limit", "Memory", "Persistent storage")) else "normal",
                   HW if name in ("vCPU req / limit", "Memory", "Persistent storage") else TXT, anchor="start")

    notes = [
        "Disk: 5 MB/s × 86,400 s × 3 days = 1.30 TB ≈ 1.18 TiB at RF 1 (before compression). 2.1 TiB keeps the volume below ~60% full; 2.5 TiB adds room for bursts and late segment deletes. Use an expandable StorageClass.",
        "Fusion HCI storage: with Fusion Data Foundation (Ceph, 3-way replica) the raw capacity used is ≈ 3× the PV size. RF 1 gets durability from storage replication, but Kafka is unavailable while kafka-0 restarts.",
        "Producer compression (lz4 / zstd) typically cuts disk and network 2-4×. Network: ≈5 MB/s in from producers + ≈5 MB/s out to the sink connector (+ Control Center / metrics, negligible).",
        "OpenShift: CFK 3.4 supports OpenShift 4.15 - 4.22; apply Red Hat SCCs as in confluent-kubernetes-examples/security/openshift-security. Routes require TLS; Kafka uses TLS passthrough (SNI) on 443, or a LoadBalancer on 9092.",
        "Sizing is a starting point for a low-throughput edge cluster (Confluent's production broker guidance, 24 cores / 64 GB, targets much larger clusters). Validate with kafka-producer-perf-test at 2-3× the target rate.",
    ]
    ny = y0 + rh * (len(rows) + 1) + 30
    for n in notes:
        s.text(40, ny, "•  " + n, 13.5, anchor="start", color=TXT)
        ny += 24
    s.save(path)


if __name__ == "__main__":
    build(Path(__file__).parent / "demo-diagram-slim.svg")
