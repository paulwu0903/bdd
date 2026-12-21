---
id: "07"
name: 門面模式
english: Facade
forces:
  - {key: F1, name: 高結構複雜度, form: 不規律型}
  - {key: F2, name: 易用性}
min: 2
required: []
---
# 07 門面模式（Facade）

## Context
Client 為了實現某個意圖必須依賴著許多介面，並且要懂得處理這些介面之間的協作。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 高結構複雜度（High Structural Complexity）— 不規律型 | 系統中存在許多的介面（Interface），而且介面之間彼此依賴，這些介面和其中依賴的組成較不規律，形成較高的結構複雜度。 | — |
| F2 | 易用性（Usability） | Client 要求套件具備易用性，希望能夠**簡化系統的使用方式**。Client 為了某個意圖，被迫了解各個介面的能力，還要調用多個介面上的操作才得以實現此意圖，易用性（Usability）實在太差了。 | — |

- F1 與 10 複合 F1 合併為「高結構複雜度」：本模式為不規律型，複合為階層型。
- F2 圖中未標名，取自說明中的「易用性 (Usability)」，Claude 命名；與「維護性」核心不同（易用性關心外部 Client 使用起來是否簡單，維護性關心維護者能否讀懂程式碼），獨立。

## Problem
如何讓 Client 在完全不知曉這些介面存在的前提下，輕而易舉地實現 Client 的意圖？

## 成立門檻
只有 2 個 Force，2 個都須成立。

## Form
```plantuml
@startuml
allowmixing
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
actor Client
package "subsystem" {
  class Facade #DDF4FF {
    + operation() : void
  }
  class A #DDFFDD
  class F #DDFFDD
  class D #DDFFDD
  class B #EEEEEE
  class C #EEEEEE
  class E #EEEEEE
  Facade --> A
  Facade --> F
  Facade --> D
  A <|-- B
  F --> B
  B --> C
  D <|-- C
  D <|-- E
  note as Facade_operation
    依序呼叫 A、F、D 的操作，
    完成 Client 的意圖（協作流程寫成 pseudocode）
  end note
  Facade::operation .. Facade_operation
  Facade_operation -[hidden]- Facade
}
Client ..> Facade
@enduml
```

- 原 Form 的 Facade 沒有列方法；上圖的 `operation()` 與其 note 依本 skill 的 Note 規範補上，表示 Facade 方法要寫協作 pseudocode（推論）。
- 配色依 Form：Facade 藍、Facade 直接使用的類別綠、子系統內部類別灰。
- PlantUML 無法把類別畫在 package 外框上，Facade 改放在子系統 package 內最上方，Client 在 package 外。

## 套用規則
- 原文：「蓋上門面類別，封裝系統內部結構，並指導 Client 依賴這個門面類別。」
- 不沿用依賴反轉之重構三步驟。
- Client 以 actor 表示（PlantUML class diagram 加 `allowmixing` 即可畫 `actor`）。
- Facade 方法的 note 要寫協作流程（呼叫哪些內部類別、順序、中間產物）。

## 版本選用
無。

## 判斷訊號（推論，以實際需求驗證後修正）
- 為了一個意圖（例如「印出 Markdown 表格的統計」），Client 必須依序呼叫多個類別，例如先 `parse`、再建立 operations、再 `printStats`，並且要知道中間產物（`Table`）。
- 需求中出現「給新手或外部使用」「一個呼叫就完成」這類易用性要求。

## 範例對照
- 初版：`MarkdownParser.parse(t : MarkdownTable) : Table`；`Table`（`- header : String[*]`、`- data : String[*][*]`）；`TableStatsPerformer.printStats(table : Table)`，note：1. 對 table 做 Total Cost 和 Count Members 統計操作，並印出統計結果。2. 必須允許維護者擴充統計操作 -> TableStatsPerformer 在擴充統計操作上必須遵守 OCP。
- 套用後：actor「菜鳥工程師」..> `StatsFacade.printMarkdownTableStats(t : MarkdownTable, statsOpsFlag : int)`；`StatsFacade` → `MarkdownParser`，..> `MarkdownTable`、`Table`、`TableStatsPerformer`、`TotalColumn`、`CountRows`。Facade 方法 note 應補上協作流程，例如：
  ```
  table = MarkdownParser.parse(t)
  依 statsOpsFlag 建立 TotalColumn／CountRows
  new TableStatsPerformer(ops).printStats(table)
  ```
- 範例同時套用了策略：`TableStatsPerformer ◇→ <<interface>> StatsOperation`（`0..*`，「perform ▶」），`TotalColumn`（加總某個數值欄位）、`CountRows`（計算列的數量）實作之；來自初版 note 第 2 點「擴充統計操作必須遵守 OCP」。

## 常見搭配與分界
- 第一個結構型模式：不處理「行為的變化」，處理的是「Client 和子系統之間的耦合」。
- 與其他模式並存：一張圖可以同時有多個 Problem 成立，範例在子系統內部同時套用策略。
- 與模組層級：門面常位於核心模組與 App 之間的整合層（見大老二分層範例的 Level 3「整合／易用性」）。
