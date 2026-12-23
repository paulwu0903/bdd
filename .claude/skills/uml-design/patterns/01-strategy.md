---
id: "01"
name: 策略模式
english: Strategy
forces:
  - {key: F1, name: 行為變動性, form: 原始型}
  - {key: F2, name: 擴充性}
  - {key: F3, name: 維護性}
min: 2
required: []
---
# 01 策略模式（Strategy）

## Context
定義了一組相關的演算法或行為，這些行為都不同，而且會持續改變。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 行為變動性（Behavioral Variation）— 原始型 | 演算法和行為有很多種，而且會改變。 | 在 ____（操作）中可抽換多種行為之一，好比 ___, ___, ___ …（不同種行為），且未來會持續擴充。 |
| F2 | 擴充性（Extensibility） | 你希望能夠讓 Client 簡單地抽換或是擴充行為。 | — |
| F3 | 維護性（Maintainability） | 演算法或是行為的實作內容暴露了太多細節，破壞可讀性、維護性。 | — |

## Problem
如何讓 Client 能夠簡單地抽換或是擴充行為。

## 成立門檻
3 個 Force 中任 2 個以上成立。使用者原話：「里面会有 3 个 forces，反正这 3 个里面只要出现 2 种就成立。」

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Context #FFFFCC {
  + <<create>> Context(strategy : Strategy)
  + clientInterface() : void
}
interface Strategy #DDF4FF {
  + {abstract} strategyInterface() : void
}
class ConcreteStrategy1 #DDFFDD {
  + strategyInterface() : void
}
class ConcreteStrategy2 #DDFFDD {
  + strategyInterface() : void
}
class ConcreteStrategy3 #DDFFDD {
  + strategyInterface() : void
}
Context o--> "1" Strategy : - strategy
Strategy <|.. ConcreteStrategy1
Strategy <|.. ConcreteStrategy2
Strategy <|.. ConcreteStrategy3
note as Context_clientInterface
  strategy.strategyInterface()
end note
Context::clientInterface .. Context_clientInterface
Context_clientInterface -[hidden]- Context
@enduml
```

## 套用規則
- 依賴反轉之重構三步驟（Dependency Inversion Refactoring 3 steps）：
  1. 封裝變動之處（Encapsulate what varies）
  2. 萃取共同行為（Abstract common behavior）
  3. 委派／複合（Delegation / Composition）
- 依賴以依賴注入（DI）解決。使用者原話：「以策略模式基本上就是建構子注入，然後建構子基本上就是在 class 下開一個與 class 同名 function」→ Context 列出建構子 `+ <<create>> Context(..., strategy : Strategy)`。
- 推導文件不寫三步驟的中間過程，直接畫套用後的圖。

## 版本選用
無。

## 判斷訊號（推論，以實際需求驗證後修正）
- F1：pseudocode 中依種類分支的 `if / else if`，例如 `attack` 依 `attackType` 分支，且需求表明種類會增加或改變。分支是在選擇**物件自己持有的一種行為**（讀取自身型別欄位），或依呼叫者直接指定的行為名稱選擇，不是解析輸入內容來決定由誰處理。
- F2：需求要求執行期間切換行為，或新增一種行為時必須修改既有方法。
- F3：單一方法的 pseudocode 塞滿多種行為的實作細節，讀者需讀完所有分支才看懂主流程。

## 範例對照
- 初版：`Hero` 有 `- attackType : String`；`attack(hero : Hero)` 的 note 以 `if (attackType == "Waterball") … else if ("Fireball") … else if ("Earth")` 寫出三種攻擊的細節。
- 套用後：移除 `attackType : String`；`Hero ◇→ <<interface>> AttackType`（多重性 1），`AttackType.attack(attacker : Hero, attacked : Hero)`；`Waterball`、`Fireball`、`Earth` 實作之，原分支內容移到各自方法的 note；`Hero` 以建構子 `+ <<create>> Hero(name : string, attackType : AttackType)` 注入。

## 常見搭配與分界
- 與責任鏈：初版都是 if-else。策略是 Client 選定一種行為並抽換；責任鏈是 if 條件在比對**輸入內容**，由輸入決定誰處理（輸入比對型）。
- 與狀態：狀態型的 if 判斷的是**同一組屬性的值域**，且操作會改變這些屬性、造成狀態轉移。
- 與樣板方法：02 樣板方法的範例外層 `GroupingStrategy` 即策略 interface，`CutBasedGroupingStrategy` 是以樣板方法實作的其中一種策略。
- 與門面：07 門面範例的子系統內部同時套用了策略（`StatsOperation`）。
