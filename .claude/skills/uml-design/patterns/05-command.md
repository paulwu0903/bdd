---
id: "05"
name: 指令模式
english: Command
forces:
  - {key: F1, name: 指令模式-F1}
  - {key: F2, name: 行為賦予}
  - {key: F3, name: 系統彈性}
min: 2
required: []
---
# 05 指令模式（Command）

## Context
你的程式中有一個類別 Application，Application 中有多道不同的指令。Application 暴露了多項操作，每一項操作對應一道指令。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | （未命名） | Application 中有多道不同的指令。Client 透過 Application 的某一操作，來請求執行某一道指令。 | — |
| F2 | 行為賦予 | 想要輕易地綁定 Application 中的各操作到各指令上，而且可以改變綁定規則。 | 「____（某一類別）有多個 ____（操作 A），每個 ____（操作 A）都尚未定義行為，我們希望能動態設定 ____（操作 A）的行為，設定成對其他類別的操作呼叫，好比設定成當 ____（操作 A）執行時，要去呼叫 ____（另一類別）的 ____（另一操作）。」 |
| F3 | 系統彈性（Flexibility；圖中原名「程式彈性」） | 希望在支援新指令、刪除既有指令時，能夠遵守 OCP，完全不修改 Application 類別中的程式碼。 | — |

- F1 使用者確認不另命名。
- F2「行為賦予」（使用者補充原文）：在行為型設計模式中，如果要套用指令模式，則必定你會先察覺到存有 Force-行為賦予 的情境。「某一類別」通常擁有多個操作（例如按鈕、快捷鍵或介面上的各種命令），這些操作在**最初定義時並未綁定具體行為**。然而系統中可能已經存在豐富的功能，由不同能力的類別負責。那我們可能就會希望在系統運行期間，動態將這些未定義具體行為的操作，綁定到有能力的類別操作上，好比：「當按下按鈕的時候，要做什麼什麼事」。也就是說，我們賦予這些操作具體的行為，讓它們在執行時，實際去呼叫其他有能力類別的操作或方法。
  - 範例句子（原文）：「在 遙控器 系統 中，當按下某個按鈕（操作 A）時，希望能動態設定這個按鈕去呼叫 電風扇 的 啟動方法，或者日後改成呼叫 冷氣機 的 開啟方法。」
- F3 與 03 責任鏈 F3、04 觀察者 F2 合併為「系統彈性」；本模式新增或移除的對象是「指令」。

## Problem
如何把每一道指令都轉變成一個物件，讓我們能夠將這些指令物件，用有彈性的方式綁定在 Application 的各項操作上？

## 成立門檻
3 個 Force 中任 2 個以上成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Client #FFFFCC
class Invoker #FFFFCC {
  + storeCommand(c : Command) : void
  + operation() : void
}
interface Command #DDF4FF {
  + {abstract} execute() : void
}
class ConcreteCommand #DDFFDD {
  + <<create>> ConcreteCommand(receiver : Receiver)
  + execute() : void
}
class Receiver #FFFFCC {
  + action() : void
}
Invoker o--> Command
Command <|.. ConcreteCommand
ConcreteCommand --> "1" Receiver : - receiver
Client ..> Invoker : storeCommand or operate
Client ..> Receiver : 創建好 ConcreteCommand\n並設定好對應的 Receiver
Client ..> ConcreteCommand
note as ConcreteCommand_execute
  receiver.action()
end note
ConcreteCommand::execute .. ConcreteCommand_execute
ConcreteCommand_execute -[hidden]- ConcreteCommand
@enduml
```

## 套用規則
- 依賴反轉之重構三步驟＋依賴注入（DI），與策略、責任鏈、觀察者相同。
- 注入方式（依「彈性最高、預設建構子」）：
  - Command 的 Receiver：建構子注入，例如 `<<create>> TurnOnTvCommand(tv : Television)`。
  - Invoker 的 commands：方法注入，例如 `+ setCommand(button : int, c : Command) : void`，對應 Form 的 `storeCommand`。F2 要求「可以改變綁定規則」，所以不用建構子。
- 使用者提醒：有「指令」不等於要套指令模式。使用者原話：「不是可能我有指令我就要套指令模式…通常指令模式应该是就是像是遥控器嘛，但是实际上我操控的是另外一个实体。」
  - 必要條件是**觸發者與執行者分離**：Invoker（遙控器、按鈕、快捷鍵、選單）本身不做事，只觸發；真正做事的是另一個實體（Receiver，例如電視、冷氣、電扇）。
  - 若類別自己的方法就是自己的行為，例如 `Hero.attack()`、`Order.cancel()`，即使需求稱它為「指令」，也不構成行為賦予，不套指令模式。
  - 需求用詞（「指令」「命令」「command」）不能當訊號；要看是否有「操作 → 另一實體的能力」的綁定，且綁定需要可設定或可更換。

## 版本選用
無。

## 判斷訊號（推論，以實際需求驗證後修正）
- Invoker 的多個操作（`press0`…`press5`）直接寫死、各自呼叫不同 Receiver 的方法，操作與動作是硬綁定的，而需求提到「可設定、可更換按鈕功能」。

## 範例對照
- 初版：`Controller` 有 `+ press0() : void` … `+ press5() : void`，class note「每一個按鈕都有對應的功能」；`Controller` → `AirConditioner`、`Fan`、`Television`（灰，各 `1`，標 control）。
- 套用後：`press0..5` 合併成 `+ press(button : int) : void {0 <= button <= 5}`，note `commands[button].execute()`；`Controller ◇→ <<interface>> Command`（多重性 `6`，標「execute ▶」）；6 個實作類別（`TurnOnAirConditionerCommand`、`TurnOffAirConditionerCommand`、`FanNextLevelCommand`、`FanPreviousLevelCommand`、`TurnOnTvCommand`、`TurnOffTvCommand`）各 → 一個 Receiver（灰，`1`）。
- 對照 Form：`Controller` 是 Invoker；`AirConditioner`／`Fan`／`Television` 是 Receiver；範例未畫 Client 與 `storeCommand`。
- `{0 <= button <= 5}` 是 OCL 風格的參數約束，畫在方法簽名後面。

## 常見搭配與分界
- 與觀察者：觀察者是一個事件觸發所有反應；指令是一個操作只觸發它綁定的那一道指令。
- 與策略：策略是 Context 抽換「一種」行為；指令是 Invoker 的多個操作各綁一個指令物件，綁定關係本身可以改。
