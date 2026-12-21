---
id: "03"
name: 責任鏈模式
english: Chain of Responsibility
forces:
  - {key: F1, name: 行為變動性, form: 輸入比對型}
  - {key: F2, name: 程式擴充性和維護性}
  - {key: F3, name: 系統彈性}
min: 2
required: []
---
# 03 責任鏈模式（Chain of Responsibility）

## Context
你的程式需要支援很多不同種類的需求，並且每個需求都對應到**一個**處理行為。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 行為變動性（Behavioral Variation）— 輸入比對型 | 需求會持續新增，而且處理各需求的行為不同。 | 在 ____（操作）執行時，得先解析 ____（輸入）的類型，每種 ___（輸入）對應的處理方式不同，好比 ___ 處理方式有：____, ____，且未來會持續擴充新的 ___（輸入）及對應處理方式。 |
| F2 | 程式擴充性和維護性（Extensibility & Maintainability） | 每個需求的處理都是一段獨立的程式碼，不同處理者之間彼此互不影響。 | — |
| F3 | 系統彈性（Flexibility） | 系統未來可能會支援新的需求，也有可能會停止支援某些需求，你希望系統能夠很有彈性地決定要支援哪些需求。 | — |

- F2 不與樣板方法 F3「擴充維護成本」合併：樣板方法 F3 的核心是重複造成的擴充成本；本 F2 的核心是處理者彼此獨立。
- F3 與 04 觀察者 F2、05 指令 F3 合併為「系統彈性」；本模式新增或移除的對象是「需求處理者」，Force note 須寫出對象。

## Problem
如何解耦需求者及所有的需求處理者，以致於能夠有彈性地在系統中決定要支援哪些需求？

## 成立門檻
3 個 Force 中任 2 個以上成立。

## Form
預設版本：責任鏈 X 樣板方法。

```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Context #FFFFCC {
  + <<create>> Context(handler : Handler)
}
abstract class Handler #DDF4FF {
  + <<create>> Handler(next : Handler)
  + handle(request) : void
  + {abstract} match(request) : boolean
  + {abstract} doHandling(request) : void
}
class ConcreteHandler1 #DDFFDD {
  + match(request) : boolean
  + doHandling(request) : void
}
class ConcreteHandler2 #DDFFDD {
  + match(request) : boolean
  + doHandling(request) : void
}
Context --> "1" Handler : - handler
Handler --> "0..1" Handler : - next
Handler <|-- ConcreteHandler1
Handler <|-- ConcreteHandler2
note as Handler_handle
  <code>
  if match(request) {
      doHandling(request)
  } else if (next != null) {
      next.handle(request)
  }
  </code>
end note
Handler::handle .. Handler_handle
Handler_handle -[hidden]- Handler
note as ConcreteHandler1_doHandling
  do handling 1
end note
ConcreteHandler1::doHandling .. ConcreteHandler1_doHandling
ConcreteHandler1_doHandling -[hidden]- ConcreteHandler1
note as ConcreteHandler2_doHandling
  do handling 2
end note
ConcreteHandler2::doHandling .. ConcreteHandler2_doHandling
ConcreteHandler2_doHandling -[hidden]- ConcreteHandler2
@enduml
```

## 套用規則
- 依賴反轉之重構三步驟＋依賴注入（DI），與策略相同。
- 預設搭配樣板方法：直接畫「責任鏈 X 樣板方法」版本，Problem 標「→ 責任鏈 + 樣板方法」。使用者原話：「责任链模式通常会搭配样板方法…因为在整列模式里面，每一个 concrete class 的方法他们可能都会有 if 什么条件，然后 else 就是指派给 next，所以这一个都是固定的模板，它可以套用样板方法。」
  - `handle` 為樣板方法（具體方法），`match`、`doHandling` 為抽象步驟。
- 注入方式：使用者原話「根據需求你可以用覺得最適合彈性最高的，預設就用建構子」。`handler`（鏈頭）與各 Handler 的 `next` 預設以建構子注入（`<<create>>`）；需求需要執行時重組鏈時可改用其他方式。

## 版本選用
- 預設：責任鏈 X 樣板方法（上方 Form）。
- 基本版（原始 Form）：`Handler` 只有抽象 `handle(request)`，各 ConcreteHandler 自行覆寫 `handle`，note 為：
  ```
  if can handle {
      do handling 1
  } else if (next != null) {
      next.handle(request)
  }
  ```

## 判斷訊號（推論，以實際需求驗證後修正）
- F1：if-else 的條件是在**比對輸入的內容／類型**（訊息字串、請求種類），只有一個處理者會處理，處理後不往下傳。
- F3：需求提到未來要新增或停止支援某些需求種類。

## 範例對照
- 初版：`WaterballBot.handle(message : Message, channel : MessageChannel)` 的 note 以 `if ("help" == message's content) … else if ("dcard" …) … else if ("currency" …)` 分別回應。
- 套用後：`WaterballBot ◆→ MessageHandler`（`1`，`- handler`）；abstract `MessageHandler` 有自我關聯 `- next 0..1`；`HelpHandler`、`DcardHandler`、`CurrencyHandler` 繼承，各自 note 為「符合則回應，否則 `next.handle(message, channel)`」。範例尚未搭配樣板方法，搭配後即上方 Form。

## 常見搭配與分界
- 與策略：初版都是 if-else；策略是 Client 選定一種行為並抽換，責任鏈是依輸入內容在執行時決定誰處理，且鏈上有哪些 Handler 可組態。
- 與觀察者：責任鏈是一個需求只由一個 Handler 處理；觀察者是一次狀態改變，所有 Observer 都反應。
- 與樣板方法：預設搭配。這是「套用一個模式後，新圖上又出現另一個 Problem」的例子（重複的程式碼＋行為變動性）。
