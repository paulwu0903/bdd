---
id: "06"
name: 狀態模式
english: State
forces:
  - {key: F1, name: 行為變動性, form: 狀態型}
  - {key: F2, name: 維護性}
  - {key: F3, name: 狀態可切換性}
min: 2
required: []
---
# 06 狀態模式（State）

## Context
你的程式中存在一個「行為會隨著狀態改變的類別」；狀態由一到多個屬性定義著。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 行為變動性（Behavioral Variation）— 狀態型 | 此類別的行為會隨著狀態而改變。 | 在 ____（某一類別）中，當 ____（1..* 個屬性組合）在不同的狀態下，會引起多道行為上的變化，好比在 ____（狀態 A）和 ____（狀態 B）下 ____（某操作）的行為不同，以及在 ____（狀態 A'）和 ____（狀態 B'）下 ____（某操作）的行為也不同（越多例子，代表變化越強）。 |
| F2 | 維護性（Maintainability） | 在許多動作（Operation）的實作中，都充斥著大量用來判斷當前狀態的條件式敘述，不好閱讀，**破壞了程式的維護性**。 | — |
| F3 | 狀態可切換性（State Switchability） | 希望允許 Client 透過改變此類別物件的狀態，來直接改變此物件行為。 | — |

- F1 補充（使用者原文）：在套用狀態模式之前，必定會先察覺到「Force-行為變動性（狀態型）」這道 Force。需求中常不會出現「狀態」兩字，但卻定義了某種狀態；要「客觀一點」地定義狀態，而不是看到「狀態」兩字才察覺。**狀態的定義是「一組屬性的某種值域」**，可視為 1 到多個屬性的進一步歸納。
  - 單一屬性：天氣的冷／熱／適中，指的是「氣溫」的值域，例如 8 度以下算冷、29 度以上算熱。
  - 多個屬性：遊戲角色有生命與體力，生命 = 體力 為「原始」、生命 < 體力 為「受傷」、生命 > 體力 為「疲憊」。
  - 範例句子（原文）：「在 冷氣機系統 中，當空調在『冷氣』、『送風』或『除濕』狀態時，其『調整風速』和『調整溫度』的行為不同。好比只有在『冷氣、送風』狀態下，才能調整溫度，而只有在『除濕狀態』下風速則必須保持在最低等級。」
- F2 與 01 策略 F3 合併為「維護性」；本模式的對象是「狀態判斷條件式」。
- F3 圖中未命名，使用者授權 Claude 命名。

## Problem
如何設計程式，使工程師能夠專注維護類別在不同狀態下的個別行為，並允許該類別物件能隨著狀態的改變而抽換自身行為？

## 成立門檻
3 個 Force 中任 2 個以上成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Context #FFFFCC {
  + publicOperation() : void
  + enterState(state : State) : void
}
abstract class State #DDF4FF {
  + {abstract} handle() : void
  + enterState() : void
  + exitState() : void
}
class ConcreteStateA #DDFFDD {
  + handle() : void
}
class ConcreteStateB #DDFFDD {
  + handle() : void
}
Context o-- "1" State : - state
State <|-- ConcreteStateA
State <|-- ConcreteStateB
note as Context_publicOperation
  state.handle()
end note
Context::publicOperation .. Context_publicOperation
Context_publicOperation -[hidden]- Context
note as Context_enterState
  this.state.exitState()
  this.state = state
  this.state.enterState()
end note
Context::enterState .. Context_enterState
Context_enterState -[hidden]- Context
@enduml
```

- 原 Form 的配色是 State 綠、ConcreteState 藍；本 skill 依範例套用後的配色統一為 State 淺藍、ConcreteState 淺綠。

## 套用規則
使用者原話：「畫完狀態機圖，就是用這個來套用狀態模式」。作法 4 步：
1. **列舉狀態**：先列舉出該類別物件存在哪些狀態，並用屬性定義清楚每個狀態（屬性值域）。
2. **畫狀態機圖**：繪製狀態機圖（State Machine Diagram），將該類別的公開操作捕捉成狀態機中的各項狀態轉移；各狀態以 note 標出屬性值域。
3. **依賴反轉之重構三步驟**：基於這張狀態機圖執行。
   - 把每個狀態視為行為變種，封裝成各個 ConcreteState 類別。
   - 將所有 ConcreteState 的操作聯集在一起，萃取出一個抽象 State 類別。
   - 把 Context 類別中會隨著狀態改變的行為，全數委派給 State 類別。
4. **實作 enterState**：在 Context 類別中實作好 `enterState` 方法，來允許 Client 依賴注入 State 來改變狀態。

畫法慣例：
- State 是 abstract class，不是 interface：多個狀態共用的行為（範例的 `pressRefundButton`、`fillTickets`、空的 `enterState`／`exitState`）放在 State 作為預設實作，子類別只覆寫不同的部分。
- 狀態機圖的 entry／exit 對應 `enterState`／`exitState`：例如 `entry / turnLight(on)` 變成 `EnoughCoins.enterState()`。
- 在該狀態下不支援的操作，以 `<<unsupported>>`（紅字）標在子類別方法上，對應狀態機圖中「該狀態沒有這個事件的轉移」。
- 狀態轉移由 ConcreteState 呼叫 `context.enterState(new X())`；note 寫「enter X state」。每個會造成轉移的方法 note 都要寫出轉移。
- 注入方式：`enterState(state : State)` 是方法注入；初始狀態依狀態機圖的初始轉移，由建構子設定。
- Context 原本 private 的輔助方法改為 `~`（package 可見），讓 State 可以呼叫；State 與 Context 放在同一個 package。
- 推導文件在「Force/Problem 圖」與「最終版」之間插入狀態機圖。

## 版本選用
無。

## 判斷訊號（推論，以實際需求驗證後修正）
- 多個公開操作的 pseudocode 中，反覆以 if 判斷同一組屬性的值域（例如 `tickets > 0`、`total == PRICE`），而且操作本身會改變這些屬性、造成狀態轉移。

## 範例對照
- 初版：`TicketSystem` 有 `- PRICE : int = 3`（static）、`- tickets`、`- total = 0`、`- lightOn = false`；`insertCoin` 的 note：
  ```
  total ++
  if tickets > 0 (有票存):
      if total == PRICE (Enough coins):
          規則：不再接受新硬幣
          動作：updateCoinsDisplay、turnLight(on)
      else:
          動作：updateCoinsDisplay
  else (沒票存):
      動作：spitCoins(1)
  ```
- 列舉狀態：SoldOut `tickets == 0`；InStock `tickets > 0 && total < PRICE`；EnoughCoins `tickets > 0 && total == PRICE`。
- 狀態機圖：

```plantuml
@startuml
[*] --> SoldOut
state SoldOut
note right of SoldOut : {tickets == 0}
state InStock
note right of InStock : {tickets > 0 && total < PRICE}
state EnoughCoins : entry / turnLight(on)
state EnoughCoins : exit / turnLight(off)
note right of EnoughCoins : {tickets > 0 && total == PRICE}
SoldOut --> SoldOut : insertCoin / spitCoins
SoldOut --> InStock : fillTickets
InStock --> InStock : insertCoin [total < PRICE] / updateCoinsDisplay
InStock --> InStock : pressRefundButton / spitCoins & updateCoinsDisplay
InStock --> EnoughCoins : insertCoin [total >= PRICE] / updateCoinsDisplay
EnoughCoins --> InStock : pressBuyButton [tickets > 0] / updateCoinsDisplay & issueOneTicket
EnoughCoins --> InStock : pressRefundButton / spitCoins & updateCoinsDisplay
EnoughCoins --> SoldOut : pressBuyButton [tickets == 0] / updateCoinsDisplay & issueOneTicket
@enduml
```

- 套用後：
  - `TicketSystem` 加 `- state : State`；輔助方法改為 `~ updateCoinsDisplay()`、`~ turnLight(on)`、`~ spitCoins(coins) {coins>=0}`、`~ issueOneTicket()`；新增 `+ enterState(state : State)`（note：exitState → 換 state → enterState）。
  - `TicketSystem ◇— State`（`1` 對 `1`）。
  - abstract `State`：abstract `insertCoin()`、`pressBuyButton()`；預設實作 `enterState()`、`exitState()`、`pressRefundButton()`（note `spitCoins(total)`）、`fillTickets(tickets) {tickets>0}`（note `this.tickets += tickets`）。
  - `InStock.insertCoin` note：`total ++` / `updateCoinsDisplay()` / `if (total == PRICE): enter EnoughCoins state`；`+ <<unsupported>> pressBuyButton()`。
  - `SoldOut.insertCoin` note：`total ++` / `spitCoins(1)`；`+ <<unsupported>> pressBuyButton()`；`fillTickets` note：`this.tickets += tickets` / `enter InStock state`。
  - `EnoughCoins`：`enterState` note `turnLight(on)`、`exitState` note `turnLight(off)`；`+ <<unsupported>> insertCoin()`；`pressBuyButton` note：`total -= PRICE` / `updateCoinsDisplay()` / `issueOneTicket()`，原圖未寫狀態轉移，依狀態機圖應補上「tickets > 0 則 enter InStock state，否則 enter SoldOut state」；`pressRefundButton` note：`spitCoins(total)` / `enter InStock state`。
- 狀態機圖中兩條 `pressRefundButton` 在 InStock 與 EnoughCoins 行為相同，推論這是被提升為 State 預設實作的依據（推論）。

## 常見搭配與分界
- 與策略：策略 F2「擴充性」是 Client 直接抽換行為並包含擴充；本模式 F3 是行為由狀態間接決定、可被外部切換。
- 與策略（維護性）：兩者共用「維護性」，策略的對象是行為實作細節，狀態的對象是狀態判斷條件式。
