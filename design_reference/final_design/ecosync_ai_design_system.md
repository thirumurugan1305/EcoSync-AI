---
name: "EcoSync AI"
description: "Light-mode sustainable AI infrastructure design system combining EcoTrack's deep forest and off-white clarity with Boostify's crisp lime accents, clean geometry, and data-first hierarchy."
---

## Overview

EcoSync AI is a simulation-based sustainable AI workload scheduling platform. Its design language balances enterprise infrastructure authority with environmental clarity: crisp warm-stone canvases (`#F8FAF4`), pure white elevated cards (`#FFFFFF`), a grounded deep-forest navigation sidebar (`#183D28`), and energetic lime-chartreuse active states (`#B8E635`) paired with dark forest ink (`#122B1C`).

All telemetry, metrics, and environmental impact figures are clearly presented as synthetic simulation outputs rather than live production data-centre controls.

## Colors

The color system derives its neutral and forest-green foundation from EcoTrack and its crisp lime highlights, soft sage-tinted containers, and coral alert accents from Boostify.

- **Primary (`#004526`) & Primary Container (`#1B5E3A`)**: Deep forest green used for primary actions, active chart series, and key infrastructure headers.
- **Accent (`#B8E635`)**: High-visibility lime-chartreuse used for the active sidebar navigation pill, primary simulation run CTA, and key eco-optimised highlights. Always paired with `#122B1C` (`on-accent`) for crisp contrast.
- **Sidebar (`#183D28`)**: Deep forest-slate navigation rail anchoring all eight pages consistently.
- **Surface Hierarchy**: Warm off-white background (`#F8FAF4`) with pure white cards (`#FFFFFF`) and subtle sage-neutral borders (`#DCE5DB`).
- **Semantic Status**: Success (`#15803D`), Warning (`#B45309`), Info (`#0369A1`), and Error/Coral (`#BA1A1A`) are reserved strictly for workload states, SLA compliance, and delta indicators.

```yaml
colors:
  accent: "#B8E635"
  on-accent: "#122B1C"
  accent-soft: "#EEF8D6"
  on-accent-soft: "#1A3309"
  sidebar: "#183D28"
  on-sidebar: "#F2F7F3"
  sidebar-muted: "#C8DED0"
  sidebar-hover: "#224E35"
  success: "#15803D"
  on-success: "#FFFFFF"
  success-container: "#DCFCE7"
  on-success-container: "#14532D"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#78350F"
  info: "#0369A1"
  on-info: "#FFFFFF"
  info-container: "#E0F2FE"
  on-info-container: "#0C4A6E"
  chart-forest: "#1B5E3A"
  chart-sage: "#44845C"
  chart-moss: "#78B98E"
  chart-lime: "#B8E635"
  chart-slate: "#64748B"
  chart-coral: "#E05248"
  light:
    primary: "#004526"
    on-primary: "#FFFFFF"
    primary-container: "#1B5E3A"
    on-primary-container: "#FFFFFF"
    secondary: "#4B6452"
    on-secondary: "#FFFFFF"
    secondary-container: "#CBE7D0"
    on-secondary-container: "#1E3526"
    tertiary: "#662731"
    on-tertiary: "#FFFFFF"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F8FAF4"
    on-background: "#191C19"
    surface: "#F8FAF4"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F2F4EF"
    surface-container: "#ECEFE9"
    surface-container-high: "#E6E9E3"
    surface-container-highest: "#E1E3DE"
    on-surface: "#191C19"
    surface-variant: "#DCE5DB"
    on-surface-variant: "#404942"
    outline: "#707971"
    outline-variant: "#C0C9BF"
  dark:
    primary: "#92D5A8"
    on-primary: "#00391E"
    primary-container: "#1B5E3A"
    on-primary-container: "#FFFFFF"
    secondary: "#B2CDB7"
    on-secondary: "#1E3526"
    secondary-container: "#344C3B"
    on-secondary-container: "#DCF8E1"
    tertiary: "#FFB2BA"
    on-tertiary: "#571C26"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#111411"
    on-background: "#E1E3DE"
    surface: "#111411"
    surface-container-lowest: "#0B0F0C"
    surface-container-low: "#191C19"
    surface-container: "#1D201D"
    surface-container-high: "#272B27"
    surface-container-highest: "#323632"
    on-surface: "#E1E3DE"
    surface-variant: "#404942"
    on-surface-variant: "#C0C9BF"
    outline: "#8A938A"
    outline-variant: "#404942"
```

## Typography

EcoSync AI pairs **Mulish** for crisp geometric headings and KPI numerals, **Instrument Sans** for dense dashboard body copy, tables, and form controls, and **Spline Sans Mono** for workload IDs, timestamps, and tabular telemetry.

```yaml
typography:
  display-lg:
    fontFamily: "Mulish"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 38px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Mulish"
    fontSize: 28px
    fontWeight: 800
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Mulish"
    fontSize: 22px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Mulish"
    fontSize: 18px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: -0.15px
  title-md:
    fontFamily: "Mulish"
    fontSize: 15px
    fontWeight: 700
    lineHeight: 20px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Every page is strictly locked to a **1440 × 900** desktop frame (`16:10` aspect ratio) with a **240px** fixed left sidebar, a **72px** top header, and a **1200px** main workspace area using a 12-column fluid CSS Grid with `16px` (`gutter-md`) and `24px` (`gutter-lg`) rhythm on a 4px/8px base unit.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 24px
  page-margin: 24px
```

## Elevation & Depth

Cards sit on a warm neutral canvas (`#F8FAF4`) using pure white (`#FFFFFF`) surfaces with crisp `1px` borders (`outline-variant` / `surface-variant`) and minimal ambient shadow, avoiding heavy drop shadows, neon glows, or glassmorphism blur.

## Shapes

Clean, modern SaaS geometry inspired by Boostify and EcoTrack: `16px` (`lg`) outer card corners, `12px` (`md`) inner panels and charts, `8px` (`DEFAULT`) inputs and secondary buttons, and `9999px` (`full`) pills for status badges, active sidebar items, and primary pill actions.

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp and understated—interactive hover states and tab switches resolve within `120ms` using `ease-out`, with zero decorative looping animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone**: Technical, transparent, and sustainability-grounded. Clear and direct without marketing hype.
- **Capitalisation**: Title Case for page headings, card headings, and navigation items; Sentence case for descriptions, tooltips, and synthetic data disclaimers.
- **Synthetic Data Transparency**: Every simulation metric, chart, and table carries clear "Simulated" or "Synthetic" context labels. No fabricated real-world data-centre savings are claimed.
- **Numeric Formatting**: All KPIs, percentages, timestamps, and table figures use `tabular-nums` for vertical alignment.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
