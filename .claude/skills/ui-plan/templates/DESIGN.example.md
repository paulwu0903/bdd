---
version: alpha
name: block-shop
description: 方塊像素風格的線上商店，畫面像遊戲裡的物品欄與工作台；沿用現行 frontend/src/styles/tokens.css。
colors:
  primary: "#5DA130"
  grass: "{colors.primary}"
  grass-hi: "#7CC04B"
  grass-lo: "#3F7A1D"
  dirt: "#8B5A2B"
  dirt-lo: "#6B4420"
  stone: "#7F7F7F"
  slot: "#C6C6C6"
  cell: "#D4D4D4"
  ink: "#1E1E1E"
  muted: "#4A4A4A"
  redstone: "#C0392B"
  gold: "#F2C230"
  on-primary: "#FFFFFF"
typography:
  px:
    fontFamily: '"Press Start 2P", "Noto Sans TC", ui-monospace, monospace'
    fontSize: 14px
    lineHeight: 1.6
  body:
    fontFamily: '"Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif'
    fontSize: 16px
    lineHeight: 1.6
  num:
    fontFamily: 'ui-monospace, "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace'
    fontSize: 16px
    lineHeight: 1.4
rounded:
  none: 0px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
components:
  button-primary:
    backgroundColor: "{colors.grass-lo}"
    textColor: "{colors.on-primary}"
    typography: "{typography.px}"
    rounded: "{rounded.none}"
    padding: "{spacing.sm}"
  button-primary-hover:
    backgroundColor: "{colors.grass}"
    textColor: "{colors.ink}"
  button-primary-active:
    backgroundColor: "{colors.grass-hi}"
    textColor: "{colors.ink}"
  header:
    backgroundColor: "{colors.dirt}"
    textColor: "{colors.on-primary}"
    typography: "{typography.px}"
    padding: "{spacing.md}"
  footer:
    backgroundColor: "{colors.dirt-lo}"
    textColor: "{colors.on-primary}"
    typography: "{typography.body}"
    padding: "{spacing.lg}"
  item-slot:
    backgroundColor: "{colors.slot}"
    textColor: "{colors.ink}"
    typography: "{typography.num}"
    padding: "{spacing.xs}"
  item-cell:
    backgroundColor: "{colors.cell}"
    textColor: "{colors.muted}"
  card-frame:
    backgroundColor: "{colors.stone}"
  badge-soldout:
    backgroundColor: "{colors.redstone}"
    textColor: "{colors.on-primary}"
  badge-discount:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.ink}"
---

# Block Shop

## Overview
方塊像素風格的線上商店，畫面像遊戲裡的物品欄與工作台。資訊密度中等，每個商品是一格物品欄，操作回饋明顯而有份量；整體偏遊戲感、輕鬆，不走精品電商的留白路線。

## Colors
- **Primary / grass (#5DA130)**：主要動作與成功狀態；按鈕底色用較深的 grass-lo 以維持白字對比，hover 改 grass、按下改 grass-hi。
- **dirt (#8B5A2B)、dirt-lo (#6B4420)**：頁首與頁尾底色，像地表與地底。
- **stone (#7F7F7F)**：卡片外框與停用狀態，不作為文字底色。
- **slot (#C6C6C6)、cell (#D4D4D4)**：物品格與表格儲存格底色。
- **ink (#1E1E1E)、muted (#4A4A4A)**：文字與 2px 粗外框；muted 用於次要說明。
- **redstone (#C0392B)**：錯誤與售完。
- **gold (#F2C230)**：折扣與價格變動提示。

## Typography
- **px**：標題、按鈕與頁首，像素字體 Press Start 2P，中文退回 Noto Sans TC。
- **body**：內文與表單，Noto Sans TC。
- **num**：價格、數量與庫存，等寬字，數字對齊。

## Layout
以 8px 為基準的間距階層（xs 4、sm 8、md 16、lg 24）；商品以固定寬度的物品格排成網格，寬 375px 時改為單欄。

## Elevation & Depth
不用柔和陰影；立體感來自內嵌的明暗邊（左上淺、右下深），按下時反轉，模擬方塊被壓下。

## Shapes
全部直角，不使用圓角；框線一律 2px 實線。

## Components
- **button-primary**：深綠底白字，像素字體；hover 與 active 依序變亮並改深色字。
- **header / footer**：泥土色底白字。
- **item-slot / item-cell**：灰色物品格，價格與數量用等寬字。
- **badge-soldout / badge-discount**：紅底白字表示售完，金底深字表示折扣。

## Do's and Don'ts
- Do：數字一律用 num 字型；停用狀態以 stone 外框加降低不透明度表示。
- Don't：不加圓角或模糊陰影；不在 stone 底上放文字（對比不足 4.5:1）。
