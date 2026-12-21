---
id: "13"
name: 工廠方法
english: Factory Method
forces:
  - {key: F1, name: 執行期創建}
  - {key: F2, name: 擴充性}
min: 2
required: []
---
# 13 工廠方法（Factory Method）

## Context
類別的某一道「行為」中，依賴著某一介面才得以實現，但是此介面的實作類別卻只能在適當的時機被創建出來。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 執行期創建（Runtime Creation） | 由於這道介面在使用上的一些限制，迫使你必須在：(1) 適當的時機才能創建。(2) 重複創建該介面的實作類別。 | — |
| F2 | 擴充性（Extensibility） | 希望在抽換欲創建出來的實作類別時，無須修改「行為」的既有程式碼。 | — |

- 兩個 Force 圖中皆未命名，名稱由 Claude 擬定。
- F2 與策略模式 F2、裝飾者 F3 為同一個 Force；本模式抽換的對象是「創建出來的類別」。

## Problem
「如何在不知曉要創建何種實作類別的情況下，還能選擇適當的時機創建或是重複創建該類別？」

## 成立門檻
只有 2 個 Force，2 個都須成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
interface Product #DDF4FF
class ConcreteProduct #DDFFDD
abstract class Context #DDF4FF {
  + anOperation() : void
  + {abstract} factoryMethod() : Product
}
class ConcreteContext #DDFFDD {
  + factoryMethod() : ConcreteProduct
}
note as Context_anOperation
  ...
  product = factoryMethod()
  ...
end note
Context::anOperation .. Context_anOperation
Context_anOperation -[hidden]- Context
Product <|.. ConcreteProduct
Context ..> Product
Context <|-- ConcreteContext
ConcreteContext ..> ConcreteProduct : <<create>>
@enduml
```

- 具體工廠方法的回傳型別寫具體型別（原圖以紅框標出 `ConcreteProduct`）。

## 套用規則
- 作法（原文）：
  1. 工廠方法是一種「樣板方法」的特殊形式。
  2. 樣板方法專注在區分行為中「變動與不變」的部分，而工廠方法也是，不過在工廠方法的情境中是「創建出來的類別型態」會變。
  3. 而更多時候我們會將變動部分委派給工廠介面，做到「組合取代繼承」的形式，來防範組合爆炸的隱患。
- 工廠介面版的結構（依範例套用後一般化）：

```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Context #FFFFCC {
  + <<create>> Context(factory : ProductFactory)
  + anOperation() : void
}
interface ProductFactory #DDF4FF {
  + createProduct() : Product
}
class ConcreteProductFactory #DDFFDD {
  + createProduct() : ConcreteProduct
}
interface Product #DDF4FF
class ConcreteProduct #DDFFDD
note as Context_anOperation
  ...
  product = factory.createProduct()
  ...
end note
Context::anOperation .. Context_anOperation
Context_anOperation -[hidden]- Context
Context --> "1" ProductFactory : - factory
Context ..> Product
ProductFactory <|.. ConcreteProductFactory
Product <|.. ConcreteProduct
ConcreteProductFactory ..> ConcreteProduct : <<create>>
@enduml
```

- 工廠介面以建構子注入 Context。
- 畫法：工廠方法比照原圖用藍字（可用 `<color:Blue>`）；具體工廠的回傳型別寫具體型別；對具體 Product 畫 `..>` 並標 `<<create>>`。

## 版本選用
| 版本 | 結構 | 何時用 |
|---|---|---|
| **工廠介面（預設）** | Context 持有 `XxxFactory` 介面，以建構子注入 | 預設。與範例套用後一致，依作法第 3 點 |
| 繼承版（Form） | Context 為 abstract，子類別覆寫 `factoryMethod` | 只有需求本身已經要求 Context 有子類別，且只有 1 組創建變動時 |

- 有 ≥ 2 組創建變動（例如 `createTunnel`、`createDatabase`）時，一律使用工廠介面，每組各一個介面（組合取代繼承）。
- 多組創建變動且產品之間**必須一致**（同一產品族）時，合併為抽象工廠（見 14）。

## 判斷訊號（推論，以實際需求驗證後修正）
- 直觀版的方法 note 在迴圈或事件中寫「創建某種 X」，例如 `tunnel = 某種 Tunnel (client)`。
- 建立時需要執行期才有的參數（例如 client），或每次事件都要建立新的實體。
- 因此無法用建構子直接注入 Product 實體，只能注入「會建立 Product 的東西」。

## 範例對照
- 初版：
  - `<<interface>> Tunnel`（`+ message() : String`、`+ disconnect() : void`；note：獲得 Client 傳送的訊息，傳完訊息就會 disconnect()）。
  - `ChatServer`（`+ start()`），note：`server = 創建&啟動 SocketServer` / 只要有新的 client 訪問 server：`tunnel = 某種 Tunnel (client)`、`message = tunnel.message()`、顯示 message。
  - `ChatServer` 依賴 `SocketServer`、`SocketClient`（灰，外部）；`SocketServer` ..> `SocketClient`（accept）。
- 基礎工廠方法（繼承版）：abstract `ChatServer` 有 `createTunnel(client : SocketClient) : Tunnel` 與 `createDatabase() : Database` 兩個工廠方法，`WaterballChatServer` 覆寫並 `<<create>>` `WaterballTunnel`。兩組創建變動用繼承會使 Tunnel 種類 × Database 種類形成組合爆炸。
- 套用後（工廠介面版）：`ChatServer` 持有 `- factory : TunnelFactory`（`1`），note 改為 `tunnel = factory.createTunnel(client)`；`WaterballTunnelFactory` 實作 `TunnelFactory`，`+ createTunnel(client : SocketClient) : WaterballTunnel`，並 `<<create>>` `WaterballTunnel`。

## 常見搭配與分界
- 與樣板方法：工廠方法是樣板方法的特殊形式，變的是「創建出來的類別型態」。兩者都適用組合取代繼承：「將每一組行為變動性，都先委派出去，之後再組合回來。」
- 與策略：策略注入的是行為本身；工廠注入的是建立行為物件的能力。F1 成立時用工廠；否則直接注入 Product 就是策略。
- 與單體：單體 F3 要「阻止」重複建立，工廠 F1 是「必須」重複建立，方向相反。
- 與抽象工廠：產品之間不需要一致 → 各自一個工廠介面；產品之間必須一致 → 抽象工廠。
