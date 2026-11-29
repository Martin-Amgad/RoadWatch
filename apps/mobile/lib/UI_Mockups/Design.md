---
name: Civic Infrastructure Assurance
colors:
  surface: '#f9f9ff'
  surface-dim: '#d4daea'
  surface-bright: '#f9f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f1f3ff'
  surface-container: '#e8eeff'
  surface-container-high: '#e3e8f9'
  surface-container-highest: '#dde2f3'
  on-surface: '#161c27'
  on-surface-variant: '#414844'
  inverse-surface: '#2a303d'
  inverse-on-surface: '#ecf0ff'
  outline: '#717973'
  outline-variant: '#c1c8c2'
  surface-tint: '#3f6653'
  primary: '#012d1d'
  on-primary: '#ffffff'
  primary-container: '#1b4332'
  on-primary-container: '#86af99'
  inverse-primary: '#a5d0b9'
  secondary: '#2c694e'
  on-secondary: '#ffffff'
  secondary-container: '#aeeecb'
  on-secondary-container: '#316e52'
  tertiary: '#002d1b'
  on-tertiary: '#ffffff'
  tertiary-container: '#00452d'
  on-tertiary-container: '#65b68e'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#c1ecd4'
  primary-fixed-dim: '#a5d0b9'
  on-primary-fixed: '#002114'
  on-primary-fixed-variant: '#274e3d'
  secondary-fixed: '#b1f0ce'
  secondary-fixed-dim: '#95d4b3'
  on-secondary-fixed: '#002114'
  on-secondary-fixed-variant: '#0e5138'
  tertiary-fixed: '#a1f4c8'
  tertiary-fixed-dim: '#86d7ad'
  on-tertiary-fixed: '#002113'
  on-tertiary-fixed-variant: '#005236'
  background: '#f9f9ff'
  on-background: '#161c27'
  surface-variant: '#dde2f3'
typography:
  headline-xl:
    fontFamily: Plus Jakarta Sans
    fontSize: 40px
    fontWeight: '700'
    lineHeight: 48px
    letterSpacing: -0.02em
  headline-xl-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 30px
    fontWeight: '700'
    lineHeight: 38px
    letterSpacing: -0.015em
  headline-lg:
    fontFamily: Plus Jakarta Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 40px
    letterSpacing: -0.015em
  headline-lg-mobile:
    fontFamily: Plus Jakarta Sans
    fontSize: 24px
    fontWeight: '700'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Plus Jakarta Sans
    fontSize: 22px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Plus Jakarta Sans
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.005em
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-lg:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-md:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.02em
  label-sm:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.04em
  data-mono:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: '500'
    lineHeight: 18px
    letterSpacing: '0'
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-sm: 1rem
  margin: 2rem
  margin-sm: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
---

## Brand & Style

This design system establishes an authoritative, reliable, and accessible interface bridging civic participation with municipal engineering operations. The visual posture avoids gimmicks, excessive embellishments, or aggressive technophilia in favor of institutional credibility, functional clarity, and public-sector transparency. 

The aesthetic is grounded in modern civic minimalism:
- **Tone:** Authoritative yet approachable, calm under critical incident reporting, structured, and rigorously functional.
- **Audience:** Everyday citizens reporting roadway hazards via mobile interfaces and municipal dispatchers or public works directors managing regional triage from desktop command displays.
- **Visual Style:** Modern, clean, and utilitarian. It prioritizes content density without visual clutter, crisp edge definitions over deep drop shadows, and structured data layout patterns optimized for rapid decision-making.

## Colors

The palette leverages natural, deep spruce and forest teals to convey stewardship, civic stability, and enduring infrastructure, paired with precise functional neutrals and explicit semantic markers for incident severity.

### Palette Architecture
- **Primary Spruce (`#1B4332`):** Primary action items, prominent civic headers, key interaction anchors.
- **Secondary Forest Teal (`#2D6A4F`):** Hover states, interactive surface borders, secondary active items.
- **Tertiary Accent Teal (`#40916C`):** Subordinate indicators, micro-interactions, low-priority accent highlights.
- **Deep Slate/Charcoal Neutrals:**
  - Ink Primary: `#1A202C` for high-contrast primary typography (WCAG AAA compliance against white).
  - Ink Muted: `#475569` for auxiliary metadata, labels, and secondary context.
  - Border & Dividers: `#E2E8F0` for crisp card edges and tabular lines.
  - Background Base: `#F8FAFC` for page canvases; `#F1F5F9` for secondary panel recesses.
  - Surface Pure: `#FFFFFF` for data cards, modals, and input fields.

### Semantic Triage & Status System
- **Severity Critical / High:** Crimson `#DC2626` text/border on `#FEF2F2` tinted container.
- **Severity Medium:** Amber `#D97706` text/border on `#FFFBEB` tinted container.
- **Severity Low / Info:** Teal `#059669` text/border on `#ECFDF5` tinted container.
- **Workflow State Tokens:**
  - *Submitted / Intake:* Slate text `#475569` on `#F1F5F9`.
  - *Under Review / In Field:* Cobalt text `#2563EB` on `#EFF6FF`.
  - *Resolved / Closed:* Emerald text `#059669` on `#ECFDF5`.

## Typography

The typographic structure pairs the solid architectural presence of **Plus Jakarta Sans** for headlines and structural landmarks with the neutral legibility of **Inter** for dense civic records, field notices, and technical data.

- **Tabular Figures & Coordinate Representation:** For coordinate readouts (GPS), report ticket numbers, and confidence metrics, render `Inter` with font-feature-settings `tnum` (tabular numbers) and `zero` (slashed zeros) enabled to ensure strict visual vertical alignment across tabular rows and incident detail panes.
- **Hierarchy:** High contrast in weight between structural labels (`label-md` at 600 weight) and analytical metadata (`body-sm` at 400 weight).
- **Legibility:** Line-height tokens preserve spaciousness to facilitate scanning under field conditions (bright sunlight or low-contrast handheld usage).

## Layout & Spacing

The layout is built on a responsive 12-column grid designed for rapid data ingestion, inspection, and real-time operational response.

- **Desktop (1024px+):** 12-column grid, `margin` of 32px (`2rem`), `gutter` of 24px (`1.5rem`). Uses fixed-width master-detail or split spatial map/worklist layouts.
- **Tablet (768px - 1023px):** 8-column grid, `margin` of 24px (`1.5rem`), `gutter` of 16px (`1rem`). Split views collapse into tabbed panes or layered drawers.
- **Mobile (<768px):** 4-column fluid grid, `margin-sm` of 16px (`1rem`), `gutter-sm` of 16px (`1rem`). Full-bleed, edge-to-edge component alignment with standard touch target margins.
- **Spatial Alignment:** Internal component padding scales predictably using `space-xs` (4px) to `space-xl` (32px), guaranteeing uniform density throughout dense audit logs and civic input forms.

## Elevation & Depth

Visual hierarchy relies on crisp geometric containment, low-contrast outlines, and subtle ambient groundings rather than aggressive drop shadows.

- **Surface Tiers:**
  - **Base Canvas:** `#F8FAFC` provides the foundational layer.
  - **Recessed Surface:** `#F1F5F9` is used for telemetry track backgrounds, map interface framing, and read-only AI raw payloads.
  - **Raised Data Layer:** `#FFFFFF` forms the primary interactive surface for cards, input blocks, and audit lists.
- **Border Architecture:** All elevated layers and cards utilize a hairline boundary (`1px solid #E2E8F0`). Under dark contrast situations, border tone steps up to `#CBD5E1`.
- **Shadow Profiles:**
  - **Resting / Low Elevation:** `0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.03)`
  - **Floating (Popovers, Inspection Drawers):** `0 10px 15px -3px rgba(15, 23, 42, 0.08), 0 4px 6px -4px rgba(15, 23, 42, 0.04)`
  - **Modal / Triage Focus:** `0 20px 25px -5px rgba(15, 23, 42, 0.1), 0 8px 10px -6px rgba(15, 23, 42, 0.04)`

## Shapes

The design system employs a refined structural curvature (`roundedness: 2`), balancing civic authority with modern software usability:
- **Base Components (Inputs, Buttons, Badges):** 8px (`0.5rem`) radius provides crisp, distinct boundaries that remain touch-friendly.
- **Structural Containers (Cards, Field Modals):** 16px (`1rem`, `rounded-lg`) corner radii define self-contained incident blocks, separating imagery, map snippets, and verification data.
- **Action Pills & Status Badges:** Fully circular or semi-pill contours are strictly reserved for incident severity chips, filter toggles, and metadata status badges to contrast against the rectilinear content grid.

## Components

### Buttons
- **Primary:** Deep Spruce background (`#1B4332`), text `#FFFFFF`, 8px radius, height 44px (touch-compliant). Hover: `#2D6A4F`. Active: `#143326`. Focus: 2px offset ring in `#52B788`.
- **Secondary:** Surface `#FFFFFF`, border `1px solid #E2E8F0`, text `#1A202C`. Hover: `#F8FAFC` with border `#CBD5E1`.
- **Destructive:** Border/surface `#FEF2F2`, text `#DC2626`. Hover: `#DC2626` background with `#FFFFFF` text.

### Civic Status & Severity Badges
- **Structure:** 6px vertical / 10px horizontal padding, radius 9999px (pill-shaped), text styled using `label-sm`.
- **Variants:**
  - *Severity High:* Surface `#FEF2F2`, text `#DC2626`, leading 6px solid dot (`#DC2626`).
  - *Severity Medium:* Surface `#FFFBEB`, text `#D97706`, leading 6px solid dot (`#D97706`).
  - *Severity Low:* Surface `#ECFDF5`, text `#059669`, leading 6px solid dot (`#059669`).
  - *Status Submitted:* Surface `#F1F5F9`, text `#475569`.
  - *Status Under Review:* Surface `#EFF6FF`, text `#2563EB`.
  - *Status Resolved:* Surface `#ECFDF5`, text `#059669`.

### Incident Cards
- Pure white background (`#FFFFFF`), `1px solid #E2E8F0`, 16px radius (`rounded-lg`).
- Standardized vertical stacking: header containing report ID and status badge, high-resolution evidence thumbnail, street address and coordinate telemetry, and municipal triage action strip.

### Form Inputs & Damage Selectors
- Standard text, coordinate fields, and text areas: background `#FFFFFF`, border `1px solid #CBD5E1`, internal padding 10px 14px, 8px radius. Text `#1A202C`, placeholder `#94A3B8`.
- Active focus state: border `#2D6A4F`, shadow outline `0 0 0 3px rgba(45, 106, 79, 0.15)`.

### Responsible AI Assurance Panel
- A distinct, dedicated callout block for AI analysis (confidence scores, pothole/crack classification, automated depth estimation).
- Border: `1px solid #E2E8F0` with a subtle spruce left accent border (3px solid `#2D6A4F`).
- Surface: `#F8FAFC`.
- Contents: Disclose AI confidence percentage using tabular numeric styling, detection timestamp, model version, and an explicit disclaimer affirming that human municipal staff retain final verification authority.