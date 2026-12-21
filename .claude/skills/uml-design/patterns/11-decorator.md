---
id: "11"
name: 裝飾者模式
english: Decorator
forces:
  - {key: F1, name: 組合爆炸}
  - {key: F2, name: 組合性}
  - {key: F3, name: 擴充性}
min: 2
required: []
---
# 11 裝飾者模式（Decorator）

## Context
某類別的職責中涉及了 N+1 變化的行為。

- 圖中標語：「N + 1 變化的行為」「先上 N 道配菜，最後再上一道主菜」。
- N 是配菜（Decorator），可以選 0 到 N 道，順序有影響；1 是主菜（ConcreteComponent），一定要有一道，而且放在最後。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 組合爆炸（Combinatorial Explosion） | 這道行為有著 N+1 變化，能形成非常多種行為組合。（P^N_0 + P^N_1 + … + P^N_N）× 主菜數量 | — |
| F2 | 設計上要有良好的組合性（Composability Requirement） | 不能將每一種排列組合都封裝至一個類別中，這樣類別的數量會隨著配菜的種類數指數級提升。 | — |
| F3 | 擴充性（Extensibility） | 希望在擴充新的行為組合時，能夠不修改既有的程式，遵守 OCP。 | — |

- F3 與策略模式 F2、工廠方法 F2 為同一個 Force（核心皆為「擴充新的行為而不改既有程式」）；本模式擴充的對象是「行為組合」。

## Problem
如何允許 Client 在不修改既有程式碼的前提下，有彈性地組出或擴充各種組合的行為？

## 成立門檻
3 個 Force 中任 2 個成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
abstract class Component #DDF4FF {
  + {abstract} operation() : void
}
class ConcreteComponent #DDFFDD {
  + operation() : void
}
abstract class Decorator #DDF4FF {
  + {abstract} operation() : void
}
class ConcreteDecoratorA #DDFFDD {
  + operation() : void
}
class ConcreteDecoratorB #DDFFDD {
  + operation() : void
}
note as Decorator_operation
  do something
  next.operation()
end note
ConcreteDecoratorA::operation .. Decorator_operation
ConcreteDecoratorB::operation .. Decorator_operation
Decorator_operation -[hidden]- ConcreteDecoratorA
Component <|-- ConcreteComponent
Component <|-- Decorator
Decorator o--> "1" Component : - next
Decorator <|-- ConcreteDecoratorA
Decorator <|-- ConcreteDecoratorB
@enduml
```

## 套用規則
- 原文：「照著這個 Form，讓主菜們直接繼承 Component 抽象類別，並讓配菜著都繼承 Decorator 抽象類別然後串成一條行為鏈子即可。」
- 主菜（ConcreteComponent）與配菜（ConcreteDecorator）同屬 Component 介面；`next : Component`。使用者確認：「配菜會繼承 decorator，而 decorator 會繼承 component，而主菜直接繼承 component，我理解本質上 decorator 和主菜介面是一樣的對吧」。
- `next` 以建構子注入，由 Client 組裝，例如 `new HideEmails(new Paragraphing(new ConsoleMessenger()))`。
- 配菜的 note 寫「處理 → 交給 next」，例如「處理 m；`next.send(m)`」。

## 版本選用
- **預設照 Form 畫**：Decorator 繼承 Component，Client 只依賴一個抽象。
- 範例的「配菜管線＋主菜終點」畫法（`MessageProcessor` 不實作 `Messenger`，另外持有 `messenger` 與 `next`，最後一道配菜呼叫 `messenger.send`）**不作預設**；只有需求明確要求「主菜與配菜是不同的介面」時才使用。

## 判斷訊號（推論，以實際需求驗證後修正）
- 子類別名稱以 And 串接多個功能，例如 `EmailHidingAndParagraphingMessenger`。
- 各子類別 note 有相同的編號步驟，只是步驟的組合不同。
- 每多一種配菜，子類別數量就成倍增加。

## 範例對照
- 初版：
  - 抽象 `Messenger`：`+ sendMessage(m : Message) : void`；`Message`（`- content : char[1..2000]`、`- createdTime : DateTime`）與 `User`（`- email`、`- nickname`）以 `- author`、`- target` 相連。
  - 子類別 `EmailHidingAndParagraphingMessenger`（note：1. 隱藏電子郵件 2. 訊息分段 3. 發送每則訊息）、`EmailFormattingAndParagraphingMessenger`（note：1. 電子郵件格式化 2. 訊息分段 3. 發送每則訊息）。
- 套用後（範例原圖為管線式）：
  - 主菜：`<<interface>> Messenger`（`+ send(m : Message[*])`）由 `ConsoleMessenger`、`DiscordMessenger` 實作。
  - 配菜：抽象 `MessageProcessor`（`+ process(m : Message[*])`）持有 `Messenger` 與自我 `- next 0..1`；`HideEmails`、`EmailFormatting`、`Paragraphing` 的 note 為「處理 m；next 存在則 `next.process(m)`，否則 `messenger.send(m)`」。
  - 依 Form 改寫時（本 skill 預設）：`MessageProcessor` 實作 `Messenger`，`next : Messenger`，note 為「處理 m；`next.send(m)`」。

## 常見搭配與分界
- 與責任鏈：兩者都有 `next` 鏈。責任鏈只有一個 Handler 處理，處理後就停止；裝飾者每一層都做事，並且一路傳到主菜。
- 與樣板方法：配菜的骨架都是「做事 → 交給 next」，可比照「責任鏈 X 樣板方法」把 `Decorator.operation()` 寫成樣板方法；**不預設搭配**，只有配菜數量多、骨架確實重複時才依 Force 判斷套用。
- 與代理人：多層包裝的代理人結構近似裝飾者。
- 組合爆炸與組合性也是「組合取代繼承」的觸發 Force（見樣板方法、工廠方法）。
