<div align="center">

<img src="assets/logo.svg" width="96" height="96" alt="Skill Forge Logo" />

# Skill Forge (스킬 포지)

**기존 `.claude` 및 `.cursor` 스킬·커맨드를 단 한 줄로 Google Antigravity 공식 규격 플러그인으로 자동 변환하고, 20,000 토큰 예산 초과(자동 퇴출)와 24KB 잘림 현상을 완벽히 해결하세요.**

[![CI & Strict Spec](https://github.com/gurodino/skill-forge/actions/workflows/ci.yml/badge.svg)](https://github.com/gurodino/skill-forge/actions/workflows/ci.yml)
[![Antigravity Plugin v1](https://img.shields.io/badge/Antigravity-Native_Plugin_v1-38bdf8)](https://antigravity.google/docs/plugins/)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_Dependencies-34d399)](https://github.com/gurodino/skill-forge)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-818cf8)](./LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/gurodino)

[**English**](./README.md) · [**한국어**](./README.ko.md) · [**Pro & 기업용 CI 라이선스**](./COMMERCIAL.md) · [**자매 프로젝트: Code Atlas**](https://github.com/gurodino/code-atlas)

<br />

<img src="assets/hero-preview.svg" width="100%" alt="Skill Forge Preview" />

</div>

---

## 왜 Claude 스킬을 그대로 복붙하면 안 될까요?

Claude용 스킬 모음집을 Antigravity에 그대로 넣으면 다음 **3가지 런타임 제한** 때문에 조용히 고장 납니다:
1. **20,000 토큰 예산 초과 시 자동 퇴출(Eviction):** 활성화된 모든 스킬 설명이 합산 `20,000` 토큰을 넘으면 **가장 설명이 긴 스킬부터 자동으로 설명이 삭제**되어 에이전트가 스킬을 호출하지 못합니다.
2. **24KB 프리로드 잘림(Truncation):** `SKILL.md` 본문이 `24,000` 바이트를 넘으면 하단 지시사항이 잘려 나갑니다 (`references/` 폴더로 분리 필수).
3. **엄격한 마켓플레이스 `plugin.json` 검증:** 이름 앞에 `"Claude"`, `"Antigravity"` 같은 접두사가 붙거나 `scripts/`에 실행 권한(`0755`)이 없으면 `--strict` 검증에서 탈락합니다.

**Skill Forge**는 외부 패키지 설치 없이 이 모든 문제를 **1초 만에 자동 변환·검증**합니다.

---

## 원클릭 설치

```bash
agy plugin install https://github.com/gurodino/skill-forge
# 또는
npx skills add gurodino/skill-forge
```

---

## 포함된 4종 핵심 스킬 & 서브에이전트

| 슬래시 커맨드 | 핵심 기능 |
| :--- | :--- |
| **`/claude-to-agy`** | `.claude/commands`, `.claude/skills`, `.claude/agents`, `.cursor/rules`를 Antigravity 네이티브 플러그인으로 자동 변환 (`>22KB` 파일 자동 분리 및 네거티브 트리거 추가) |
| **`/budget-doctor`** | 워크스페이스 및 글로벌 스킬의 `20,000` 토큰 점유율 측정 & 퇴출 위험 스킬 인터랙티브 대시보드 생성 |
| **`/skill-lint`** | `plugin.json` v1 스키마, 브랜드 네이밍 규칙, `SKILL.md` 용량, `rules/` 글로브 문법, `0755` 권한 정밀 검사 |
| **`/skill-scaffold`** | 모범 사례(`SKILL.md` + `references/` + `0755` 실행 스크립트)가 적용된 신규 스킬 템플릿 즉시 생성 |
| **`migration-auditor`** | 기존 멀티 툴 레포지토리를 안전하게 분석해 마이그레이션 플랜을 세우는 읽기 전용 서브에이전트 |

---

## 함께 쓰면 완벽한 [@gurodino](https://github.com/gurodino) 플러그인 시리즈

* [**Code Atlas**](https://github.com/gurodino/code-atlas) — 코드베이스 인터랙티브 HTML5 의존성 지도, PR 영향도(Blast Radius) 레이더, 온보딩 투어 & `A+` 아키텍처 성적표
* [**Skill Forge**](https://github.com/gurodino/skill-forge) — Claude/Cursor 스킬 자동 변환기, 20k 토큰 최적화 닥터 & 공식 규격 린터

유용하셨다면 우측 상단 **⭐️ Star**와 [**❤️ Sponsor**](https://github.com/sponsors/gurodino)로 응원해 주세요!
