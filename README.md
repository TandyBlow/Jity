<p align="center">
  <img src="docs/assets/readme/banner.svg" alt="JITY — Browser-based interactive narrative" width="100%">
</p>

<h1 align="center">Jity</h1>
<p align="center"><strong>Write your next move. Let the world respond.</strong></p>
<p align="center">A browser-based interactive narrative game and on-device AI research prototype.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Research-BNBU%20FYP%202026-6157B8?style=flat-square" alt="BNBU FYP 2026">
  <img src="https://img.shields.io/badge/Next.js-15-111827?style=flat-square&logo=nextdotjs" alt="Next.js 15">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Inference-WebAssembly-E5A84B?style=flat-square" alt="WebAssembly">
  <img src="https://img.shields.io/badge/Status-Research%20prototype-64748B?style=flat-square" alt="Research prototype">
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#gameplay">Gameplay</a> ·
  <a href="#how-it-works">Architecture</a> ·
  <a href="#evaluation">Evaluation</a> ·
  <a href="#getting-started">Get started</a> ·
  <a href="#team--citation">Team &amp; citation</a>
</p>

---

## Overview

Jity explores how to build a free-form interactive narrative without asking a large language model to manage the entire game. Players describe what they want to do in natural language; the game interprets their actions, resolves them against a structured world, and narrates the resulting events.

Unlike a text-only chatbot, Jity maintains explicit characters, locations, inventory, relationships, tasks and world events. Small models and deterministic rules handle bounded decisions, while a local language model writes open-ended narrative text. The browser performs simulation and inference without requiring a cloud LLM for every turn.

| Feature | What it offers |
| --- | --- |
| **Free-form play** | Type an action instead of following a fixed dialogue tree. |
| **Persistent world** | Actions affect structured state, inventory and task progress across turns. |
| **Local inference** | GGUF language models and task-specific ONNX models execute in the browser. |
| **Offline play** | After required model and world resources are prepared, local turns can proceed without the server. |

Jity is an undergraduate FYP-I project. The current research implementation is maintained on the [agent branch](https://github.com/TandyBlow/Jity/tree/agent); its product entry point is `/world-local`.

## Gameplay

Move between locations, examine and use items, interact with characters and advance tasks through natural-language actions. The game resolves the action before generating the scene.

In one recorded task scenario, a player picks up, wears and inspects a pair of goggles. Each action advances a different task condition. Reloading after the second action restores progress; the third action can then complete the task.

The research worlds provide predefined content for testing these interactions. Jity does not claim ownership of third-party fictional settings.

### Interface

<p align="center">
  <img src="docs/assets/readme/world-local.jpg" alt="Current Jity browser-local interface after a real player action, showing narrative, current tasks, saved checkpoints and local persistence" width="100%">
</p>
<p align="center"><em>Jity /world-local · Campus service alley · Qwen3-1.7B narration · November 24 playtest replay.</em> <a href="https://github.com/TandyBlow/Jity/blob/agent/artifacts/goal/narration/run130-default-v13-5turn.json">Experiment record</a></p>
<details>
<summary>West corridor · Qwen3-4B narration</summary>

<p align="center"><img src="docs/assets/readme/world-webllm-4b.jpg" alt="West corridor playtest replay showing Qwen3-4B model narration and the saved world state" width="100%"></p>
<p align="center"><em>Qwen3-4B via WebLLM · Historical playtest replay.</em> <a href="https://github.com/TandyBlow/Jity/blob/agent/artifacts/goal/narration/run93-webllm-4b-10turn.json">Experiment record</a></p>

</details>


<details>
<summary>Earlier server-backed prototype — repository acceptance screenshot</summary>



<p align="center">
  <img src="docs/assets/readme/legacy-world.png" alt="Actual earlier Jity world engine interface with narrative history, actions and state inspection" width="100%">
</p>
<p align="center"><em>Earlier playable prototype: screenshot from the /world acceptance run, not the current /world-local product.</em> <a href="https://github.com/TandyBlow/Jity/blob/agent/artifacts/next-acceptance/narration-model-r1/world-before-refresh.png">Original artifact</a></p>

</details>

## How it works

<p align="center">
  <img src="docs/assets/readme/workflow.svg" alt="Jity workflow: player input, semantic interpretation, rule-based simulation, committed state, local narrative and persistence" width="100%">
</p>

A turn combines three kinds of computation:

- **Semantic interpretation.** Rules, task-specific models and, depending on configuration, a small generative model interpret an action, identify targets and make bounded decisions.
- **World simulation.** The TypeScript engine resolves player actions and world events, applies permitted state changes, and commits the resulting structured state.
- **Narration.** A local language model receives resolved events and writes the scene. Generated prose cannot directly change authoritative game state.

This separation makes state transitions inspectable and testable without restricting narration to a fixed script. It does not guarantee factual consistency in every generated sentence: narrative text can still contradict the recorded state.

| Layer | Implementation |
| --- | --- |
| Web application | Next.js 15, React 19, TypeScript |
| Local world engine | Browser-side action resolution, state transitions, event processing and replay |
| Generative inference | wllama, GGUF models, WebAssembly |
| Task-specific inference | ONNX Runtime Web and deterministic rules |
| Persistence | IndexedDB; optional snapshot synchronization |

Explore the [architecture design](https://github.com/TandyBlow/Jity/blob/agent/design/goal/architecture.md), [development ledger](https://github.com/TandyBlow/Jity/blob/agent/design/goal/ledger.md) and [model manifest](https://github.com/TandyBlow/Jity/blob/agent/artifacts/goal/model-manifest.json).

## Evaluation

The November 2026 FYP-I thesis evaluated game-state correctness, turn latency and persistence using scripted scenarios. The comparisons below used different workloads and should be interpreted independently.

<p align="center">
  <img src="docs/assets/readme/evaluation.svg" alt="Two separate experiments: eight scenarios, 264.4 versus 61.9 seconds; twenty inputs, 101.5 versus 22.0 seconds" width="100%">
</p>

### Structured state and task correctness

Eight fixed scenarios compared a hybrid semantic workflow (rules, task-specific models and a local 0.6B language model) with a local generative semantic workflow without task-specific models. Both used the same game rules and narration setup.

| Metric | Hybrid semantics | Generative semantics |
| --- | ---: | ---: |
| Completed scenarios | 8/8 | 8/8 |
| State checks passed | **48/48** | 26/48 |
| Task checks passed | **14/14** | 11/14 |
| Expected achievements | **3/3** | 0/3 |
| Mean full-turn duration | **61.9 s** | 264.4 s |

Source: FYP-I thesis, §12.1.

### Removing the semantic language model

A separate desktop experiment used the same 20 player inputs across two configurations. The faster configuration used rules and task-specific models for semantic processing, while retaining the 1.7B narrative model.

| Metric | Result |
| --- | ---: |
| Mean full-turn duration, hybrid | 101.5 s |
| Mean full-turn duration, without semantic LLM | **22.0 s** |
| Completed turns, without semantic LLM | 20/20 |
| History entries restored after reload | 20/20 |
| 0.6B model requests / fallbacks | 0 / 0 |

The latter configuration took approximately 22% of the hybrid turn duration in this workload. See thesis §8.5.3 and the [20-turn evidence](https://github.com/TandyBlow/Jity/blob/agent/results/product/evidence/smoke-micro-only-final-turns20-20261129.json).

Additional evidence: [offline turns](https://github.com/TandyBlow/Jity/blob/agent/results/product/evidence/smoke-offline-micro-20261129.json) · [server-blocked turns](https://github.com/TandyBlow/Jity/blob/agent/results/product/evidence/smoke-server-blocked-micro-20261129.json) · [two-device synchronization](https://github.com/TandyBlow/Jity/blob/agent/artifacts/goal/sync/two-device-20261202.json).

**Limitations.** These are controlled prototype experiments, not general performance guarantees. In another desktop workload, the default hybrid configuration produced visible text in 2.7–11.9 s, while full turns took 44.9–71.3 s. A short mobile interaction completed on a Redmi K70E, but a more complex input timed out. Offline tests ran after resource preparation. Neither offline capability nor state checks establish narrative quality across arbitrary stories. The thesis did not include an independent reader study.

## Getting started

### Browser-local research implementation

Prerequisites: Node.js 20+, npm, a modern desktop browser with WebAssembly support, and adequate memory and disk space for model files.

```bash
git clone --branch agent https://github.com/TandyBlow/Jity.git
cd Jity/frontend
npm ci
npm run fetch-models
npm run dev
```

Open [http://localhost:3000/world-local](http://localhost:3000/world-local).

**Model availability:** the fetch script downloads pinned base Qwen3 models (approximately 1.5 GB combined). The experimental default fine-tuned 1.7B narration model and some task-specific model artifacts are not distributed by that script. For a base-model configuration without task-specific micro-models, try [this explicit configuration](http://localhost:3000/world-local?narrationModel=qwen3-1.7b&micro=0). It is not the thesis's micro-model experiment. Additional assets from the research environment are needed for exact reproduction of the reported configurations. A cloud LLM API key is not required for the browser-local path.

### Repository map

| Path on agent | Contents |
| --- | --- |
| [frontend/src/app/world-local](https://github.com/TandyBlow/Jity/tree/agent/frontend/src/app/world-local) | Browser-local game interface |
| [frontend/src/lib/world-engine/local](https://github.com/TandyBlow/Jity/tree/agent/frontend/src/lib/world-engine/local) | Local simulation and state management |
| [frontend/public/worlds](https://github.com/TandyBlow/Jity/tree/agent/frontend/public/worlds) | Structured world presets |
| [design/goal](https://github.com/TandyBlow/Jity/tree/agent/design/goal) | Architecture and engineering decisions |
| [results/product/evidence](https://github.com/TandyBlow/Jity/tree/agent/results/product/evidence) | Recorded product experiments |
| [artifacts](https://github.com/TandyBlow/Jity/tree/agent/artifacts) | Model manifests and acceptance evidence |

For frontend development checks:

```bash
cd frontend
npm test
npm run typecheck:world
```

<details>
<summary>Legacy server-backed implementation</summary>

The earlier FastAPI/SQLite campaign system, RAG pipeline, curator and branching timeline remain part of the repository's development history. They are distinct from the browser-local workflow. The previous [setup and development guide](https://github.com/TandyBlow/Jity/blob/0e83435402a24f7efde15cd109fe5b264bb13c09/README.md) describes that implementation.

</details>

## Team & citation

Developed as an undergraduate FYP at the **Department of Computer Science, Beijing Normal-Hong Kong Baptist University (BNBU)**.

| Team member | Contributions (as declared in the thesis) |
| --- | --- |
| Zhenqi Tian | Project lead; game mechanics, browser-local workflow and architecture, model training, experiments and integration |
| Junrong Zeng | API-based baseline, memory and timeline recovery, interface development, model experiments and automated testing |
| Haitong Sun | Interface and narrative presentation, persistence experiments, task-specific model and language realization studies |

Supervisor: Dr. Dyce Zhao.

**JITY: A Browser-Based On-Device Multi-Model Workflow for Interactive Narrative Generation**

FYP-I thesis, November 2026. Undergraduate project report, not a peer-reviewed publication.

```bibtex
@unpublished{tian2026jity,
  title  = {JITY: A Browser-Based On-Device Multi-Model Workflow
            for Interactive Narrative Generation},
  author = {Tian, Zhenqi and Zeng, Junrong and Sun, Haitong},
  year   = {2026},
  note   = {Undergraduate FYP-I thesis,
            Beijing Normal-Hong Kong Baptist University}
}
```

### License & acknowledgments

The previous project README identifies the project license as MIT; a standalone root license file has not yet been added. Third-party models, datasets and fictional settings have their own terms.

The earlier 3D dice overlay uses [open-dice-dnd](https://github.com/richardhealy/open-dice) v1.3.1 (MIT). Its license notice must accompany distributions using the library. We also acknowledge the open-source inference runtimes and model developers used in the project.

---

<p align="center">
  <strong>Jity · Interactive Narrative Research</strong><br>
  BNBU — Final Year Project, 2026<br><br>
  <a href="#jity">Back to top ↑</a>
</p>
