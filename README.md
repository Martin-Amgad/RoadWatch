<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24&height=220&section=header&text=RoadWatch&fontSize=72&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=AI-Powered%20Road%20Damage%20Reporting&descAlignY=58&descSize=22" alt="RoadWatch banner"/>

<a href="https://git.io/typing-svg">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3000&pause=800&color=F7B731&center=true&vCenter=true&width=700&lines=📸+Snap+a+pothole;🧠+AI+detects+the+damage;📍+GPS+tags+the+location;🗂️+Nearby+reports+get+grouped;🚧+Staff+fix+what+matters+first" alt="Typing animation"/>
</a>

<br/>

![Flutter](https://img.shields.io/badge/Flutter-02569B?style=for-the-badge&logo=flutter&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![YOLOv8](https://img.shields.io/badge/YOLOv8n-FFB400?style=for-the-badge&logo=ultralytics&logoColor=black)
![Postgres](https://img.shields.io/badge/PostGIS-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![scikit-learn](https://img.shields.io/badge/DBSCAN-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)

![Status](https://img.shields.io/badge/status-in%20development-orange?style=flat-square)
![Duration](https://img.shields.io/badge/duration-4%20weeks-blueviolet?style=flat-square)
![Team](https://img.shields.io/badge/team-6%20members-success?style=flat-square)
![License](https://img.shields.io/badge/license-not%20selected-lightgrey?style=flat-square)

</div>

---

## 🚀 What is RoadWatch?

A citizen photographs road damage. The system detects it, rates it, locates it, groups it with nearby reports, and puts it in front of municipal staff in priority order.

```mermaid
flowchart LR
    A[📸 Photo] --> B[🧠 YOLOv8n detection]
    B --> C[⚠️ Preliminary severity]
    C --> D[📍 GPS-tagged report]
    D --> E[🗂️ DBSCAN grouping]
    E --> F[🧑‍💼 Prioritized staff review]
    F --> G[✅ Resolved]

    style A fill:#3498db,color:#fff,stroke:none
    style B fill:#9b59b6,color:#fff,stroke:none
    style C fill:#e67e22,color:#fff,stroke:none
    style D fill:#1abc9c,color:#fff,stroke:none
    style E fill:#f1c40f,color:#000,stroke:none
    style F fill:#e74c3c,color:#fff,stroke:none
    style G fill:#2ecc71,color:#fff,stroke:none
```

> [!IMPORTANT]
> 🤖 AI severity is a **preliminary, image-based indicator**, not a professional engineering assessment.
> 📍 Proximity does **not** prove two reports describe the same damage.
> 🧑‍⚖️ Staff make the final decisions. Reports are **never** deleted or merged automatically.

---

## 🎯 The Two Interfaces

| 📱 Citizen App (Flutter)            | 🖥️ Staff Dashboard (React)             |
| ---------------------------------- | ------------------------------------- |
| Capture or pick a photo            | Severity-sorted report list           |
| See category, confidence, severity | Filter by category and status         |
| Auto-attach GPS + optional note    | Report detail with photo and location |
| Submit and get a report ID         | 🔁 Potential duplicate groups          |
| Clear errors, no crashes           | Update status                         |

Both talk to **one FastAPI backend**. Clients never run ML or clustering.

---

## 🧱 Architecture

```mermaid
flowchart TB
    M[📱 Flutter App] -->|HTTPS| API
    D[🖥️ React Dashboard] -->|HTTPS + X-API-Key| API
    subgraph API[⚙️ FastAPI Backend]
        V[Validation] --> Y[YOLOv8n inference]
        Y --> S[Severity rules]
        S --> C[DBSCAN clustering]
    end
    API --> DB[(🗄️ PostgreSQL + PostGIS)]
    API --> ST[(🖼️ Supabase Storage)]

    style API fill:#0f3460,color:#fff,stroke:#e94560
    style DB fill:#4169E1,color:#fff
    style ST fill:#3ECF8E,color:#000
```

**Two-step flow:** `POST /api/v1/analyze` returns detections, severity, and an `analysis_id`. `POST /api/v1/reports` submits that analysis with location and description.

---

## 🛠️ Tech Stack

| Layer        | Technology                                             |
| ------------ | ------------------------------------------------------ |
| 📱 Mobile     | Flutter (Android demo)                                 |
| 🖥️ Dashboard  | React                                                  |
| ⚙️ Backend    | Python + FastAPI                                       |
| 🧠 Detection  | YOLOv8n (Ultralytics), fine-tuned on RDD2022           |
| ⚠️ Severity   | Documented rule-based score (`ml/severity/rules.yaml`) |
| 🗂️ Duplicates | DBSCAN + haversine metric (scikit-learn)               |
| 🗄️ Data       | PostgreSQL + PostGIS on Supabase                       |
| 🖼️ Images     | Supabase Storage                                       |

> Hosting is tracked in `docs/decisions/decisions.md` (DEC-11).

---

## ✅ MVP Scope

- [ ] 📸 Photo capture / gallery pick in the app
- [ ] 🔍 Image validation + real YOLOv8n inference
- [ ] 🏷️ Category, confidence, preliminary severity shown; no-detection handled
- [ ] 📍 GPS (required) + optional description
- [ ] 💾 Image and report persisted, report ID returned
- [ ] 📋 Dashboard list, highest severity first, filters by category and status
- [ ] 🔁 Report detail and potential duplicate groups
- [ ] 🔄 Status flow: `Submitted` → `Under Review` → `Resolved`
- [ ] 🧪 Unit/integration tests, model evaluation, documented limitations

Anything else is **parked** until Milestone 4.

---

## 🔄 Report Lifecycle

<div align="center">

![Submitted](https://img.shields.io/badge/Submitted-3498db?style=for-the-badge)
➜
![Under Review](https://img.shields.io/badge/Under%20Review-f39c12?style=for-the-badge)
➜
![Resolved](https://img.shields.io/badge/Resolved-2ecc71?style=for-the-badge)

</div>

Forward only, one step at a time.

**Severity labels:**
![Low](https://img.shields.io/badge/Low-2ecc71?style=flat-square)
![Medium](https://img.shields.io/badge/Medium-f1c40f?style=flat-square)
![High](https://img.shields.io/badge/High-e74c3c?style=flat-square)
![None](https://img.shields.io/badge/None-95a5a6?style=flat-square)

---

## 🗺️ 4-Week Roadmap

| Week | Focus                                                  | Milestone                                |
| ---- | ------------------------------------------------------ | ---------------------------------------- |
| 1️⃣    | Contracts, schema, vocabulary, dataset, stub endpoints | **M1** Signed contracts, stubs reachable |
| 2️⃣    | Baseline model, real upload and persistence            | **M2** Photo + GPS stored and visible    |
| 3️⃣    | Real AI integration, DBSCAN, filters, auth             | **M3/M4** Full MVP, core freeze          |
| 4️⃣    | Evaluation, deployment, hardening, demo                | **M5/M6** Deployed, rehearsed            |

---

## 👥 Team Roles

|      | Role                  | Owns                            | Folder                         |
| ---- | --------------------- | ------------------------------- | ------------------------------ |
| 📱 M1 | Mobile                | Flutter app                     | `apps/mobile`                  |
| ⚙️ M2 | Backend & Security    | API, validation, auth           | `services/api`                 |
| 🗄️ M3 | Database & Geo        | Schema, migrations, data access | `infra/db`                     |
| 👁️ M4 | Computer Vision       | Dataset, training, `detect()`   | `ml/damage_detection`          |
| 🧮 M5 | Severity & Clustering | `severity()`, `cluster()`       | `ml/severity`, `ml/clustering` |
| 🖥️ M6 | Dashboard & Deploy    | React dashboard, hosting        | `apps/dashboard`               |

---

## 📂 Repository Layout

```text
RoadWatch/
├── 📱 apps/
│   ├── mobile/            Flutter citizen app
│   └── dashboard/         React staff dashboard
├── ⚙️ services/api/       FastAPI backend
├── 🧠 ml/
│   ├── damage_detection/  Training + detect()
│   ├── severity/          Rules + severity()
│   └── clustering/        DBSCAN cluster()
├── 🗄️ infra/db/           Migrations
├── 🧪 tests/              unit/ and integration/
├── 🧰 scripts/            Seed and cleanup
├── 📊 data/               Dataset notes only
└── 📚 docs/               Contract, schema, vocabulary, decisions
```

---

## 📖 Read Before You Code

| Document                                                             | Purpose                                     |
| -------------------------------------------------------------------- | ------------------------------------------- |
| [`Agents.md`](Agents.md)                                             | Architecture rules for humans and AI agents |
| [`contributing.md`](contributing.md)                                 | Git workflow, PRs, code style               |
| [`docs/architecture/vocabulary.md`](docs/architecture/vocabulary.md) | Exact strings and field names               |
| [`docs/api/contract.md`](docs/api/contract.md)                       | Endpoints and JSON shapes                   |
| [`docs/decisions/decisions.md`](docs/decisions/decisions.md)         | Why things are the way they are             |
| [`docs/prompt-template.md`](docs/prompt-template.md)                 | Template for prompting coding agents        |
| [`docs/Weekly Agenda/Week1.md`](docs/Weekly%20Agenda/Week1.md)       | Current week's tasks                        |

---

## 🔐 Responsible Data & AI

- 🖼️ Demos use fabricated or approved public images only
- 🙈 Blur faces and license plates in local photos
- 🔑 No credentials, datasets, or model weights in git
- 📜 Dataset license and version documented before use
- ✅ Uploads validated: type, size, coordinate ranges
- 🏷️ All AI output labeled **preliminary**
- 🧑‍💼 Clusters are suggestions, staff decide

---

## 🤝 Workflow

```text
pick task ID → branch from main → small commits → PR → 1 review → squash merge
```

Branch format: `feature/T2.3-stub-endpoints`
Commit format: `feat(api): add image size validation`

---

## 🏁 Getting Started

> 🚧 No runnable app yet. Foundations are in progress.

1. 📥 Clone the repo
2. 📖 Read `Agents.md` and `contributing.md`
3. 🗂️ Pick a task from the board (Week 1 list)
4. 🌱 Branch, build, test, open a PR

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24&height=120&section=footer" alt="footer"/>

**Built by a 6-member student team 🚧 Safer roads start with a photo.**

</div>