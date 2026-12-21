---
version: alpha
name: {{product-name}}
description: {{one-sentence look and feel}}
colors:
  primary: "{{primary hex}}"
  {{color token}}: "{{hex or {colors.token}}}"
typography:
  {{typography token}}:
    fontFamily: '{{font stack}}'
    fontSize: {{size}}px
    lineHeight: {{line height}}
rounded:
  {{rounded level}}: {{radius}}px
spacing:
  {{spacing level}}: {{space}}px
components:
  {{component-name}}:
    backgroundColor: "{colors.{{color token}}}"
    textColor: "{colors.{{color token}}}"
    typography: "{typography.{{typography token}}}"
    rounded: "{rounded.{{rounded level}}}"
    padding: "{spacing.{{spacing level}}}"
---

# {{Product Name}}

## Overview
{{personality, audience, density, emotional tone}}

## Colors
- **{{palette role}} / {{color token}} ({{hex}})**：{{usage}}

## Typography
- **{{typography token}}**：{{usage}}

## Layout
{{spacing scale, grid, breakpoints}}

## Elevation & Depth
{{surface hierarchy and shadow approach}}

## Shapes
{{corner radius and border approach}}

## Components
- **{{component-name}}**：{{appearance and states}}

## Do's and Don'ts
- Do：{{guardrail}}
- Don't：{{anti-pattern}}
