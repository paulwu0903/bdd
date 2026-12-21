---
id: "14"
name: 抽象工廠
english: Abstract Factory
forces:
  - {key: F1, name: 工廠介面增生}
  - {key: F2, name: 產品族一致性}
min: 2
required: []
---
# 14 抽象工廠（Abstract Factory）

## Context
你的程式中存有多個「工廠介面」。通常是因為你剛套用完多次工廠方法模式。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 工廠介面增生（Factory Proliferation） | 由於你套用了多次工廠方法模式，所以催生出了許多的工廠介面，並且程式中的諸多 Client 類別依賴著各種工廠介面。 | — |
| F2 | 產品族一致性（Product Family Consistency） | 這一組工廠介面生產的產品物件們必須要有一致的實作，才得以實現某一高階意圖。但這件事在程式中是無法保證的，程式的維護者可能會不小心依賴注入「實作不一致」的工廠組合，導致產生出「實作不一致」的產品組合。 | — |

- 兩個 Force 圖中皆未命名，名稱由 Claude 擬定。
- F1 只會出現在「已套過工廠方法」的圖上，屬於套用模式後的第二輪 Force 偵測。

## Problem
「如何在程式中強制工廠組合的一致性，以致於創建出來的產品組合，能有效協作來實現個別需求？」

## 成立門檻
只有 2 個 Force，2 個都須成立。只有 F1（多個工廠，但產品之間不必搭配）時，維持各自獨立的工廠介面。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Client #FFFFCC
interface AbstractFactory #DDF4FF {
  + createProductA() : AbstractProductA
  + createProductB() : AbstractProductB
}
class ConcreteFactory1 #DDFFDD {
  + createProductA() : ProductA1
  + createProductB() : ProductB1
}
class ConcreteFactory2 #DDFFDD {
  + createProductA() : ProductA2
  + createProductB() : ProductB2
}
interface AbstractProductA #DDF4FF
interface AbstractProductB #DDF4FF
class ProductA1 #DDFFDD
class ProductA2 #DDFFDD
class ProductB1 #DDFFDD
class ProductB2 #DDFFDD
note right of ConcreteFactory1
  產品族：1
end note
note right of ConcreteFactory2
  產品族：2
end note
Client --> AbstractFactory
Client --> AbstractProductA
Client --> AbstractProductB
AbstractFactory <|.. ConcreteFactory1
AbstractFactory <|.. ConcreteFactory2
AbstractProductA <|.. ProductA1
AbstractProductA <|.. ProductA2
AbstractProductB <|.. ProductB1
AbstractProductB <|.. ProductB2
ConcreteFactory1 ..> ProductA1 : <<create>>
ConcreteFactory1 ..> ProductB1 : <<create>>
ConcreteFactory2 ..> ProductA2 : <<create>>
ConcreteFactory2 ..> ProductB2 : <<create>>
@enduml
```

- 原圖 `createProductA() : void`、`createProductB() : void` 的回傳型別視為筆誤，改為 `AbstractProductA`、`AbstractProductB`。
- 原圖以紅、綠兩色區分兩個產品族；本 skill 照統一配色（淺藍＝抽象、淺綠＝具體），產品族改用命名前綴表示，並在 ConcreteFactory 加 note「產品族：<前綴>」。

## 套用規則
- 作法（原文）：
  - 什麼時候會套用抽象工廠模式？當你套完多次工廠方法之後，發現這一群一組工廠介面生產的產品物件們必須要有一致的實作，才得以實現某一高階意圖。
  - 怎麼套？將所有工廠方法合併進去抽象工廠介面之中，並讓所有原先依賴工廠的 Client，改成依賴抽象工廠介面就行。
- 抽象工廠以建構子注入原先依賴各工廠的 Client。
- 產品族以命名前綴表示（例如 `Base`、`Hard`），ConcreteFactory 加 note「產品族：Base」。

## 版本選用
無。與工廠方法的分界見下方。

## 判斷訊號（推論，以實際需求驗證後修正）
- F1：套完工廠方法後，同一個（或多個）Client 依賴 2 個以上的工廠介面。
- F2：需求中出現「主題、版本、平台、難度、風格」這類詞，而且不同產品必須屬於同一種，例如 Base 關卡要配 Base 傳送門，困難模式的區域要配困難模式的關卡。

## 範例對照
- 初版（闖關遊戲）：
  - `Game`（`start`、`over`、`isGameOver`，note `floor1.access(player)`）— `Floor`（`- floor1`）。
  - `Floor`：`- maxRegions : int {>=1}`、`+ access(player)`（主迴圈：玩家活著就每次通關後視機率發生三件事之一、`portal = player.selectPortal(region.portals)`、`portal.access(player)`；否則 `game.over()`），自我關聯 `0..1 - nextFloor`，`<<create>>` `Region`、`Portal`。
  - `Region.access`：`stage = Stage(this floor)`、`stage.play(player)`、`if stage.failed(): player.loseGame()`；`<<create>>` `Stage`。
  - `Portal.access`：讓 player 從某一邊 region 移動到另外一邊 region。
  - `Stage`：`- fail : int = 0`、`play`（逐題問答，答錯 `fail++`）、`failed()`（`fail >= 2`），持有 3 個 `Question`；`Question` ◆ `Answer`。
  - `Player`：`- alive : boolean = true`、`answer`、`selectPortal`、`loseGame`（`alive=false`）、`isAlive`。
- 套用多次工廠方法後：
  - `Floor` 依賴 `<<interface>> RegionFactory`（`createRegion(f : Floor) : Region`）與 `<<interface>> PortalFactory`（`createPortal(p1, p2) : Portal`）；`BaseRegion` 依賴 `<<interface>> StageFactory`（`createStage(f : Floor) : Stage`），note 改為 `stage = stageFactory.createStage(floor)`。
  - 實作 `BaseRegionFactory`、`BaseStageFactory`、`BasePortalFactory`，各自 `<<create>>` `BaseRegion`、`BaseStage`、`BasePortal`。
  - 產品端同時套了裝飾者（`RegionDecorator`、`PortalDecorator`）與樣板方法（abstract `Stage` 的 `# loadQuestions()`）。
  - 此時已具備 F1：`Floor` 與 `BaseRegion` 依賴 3 個工廠介面，且 3 個產品都屬於「Base」這一族。
- 套用抽象工廠後：
  - 3 個工廠介面合併為 `<<interface>> FloorAbstractFactory`：`+ createRegion(f : Floor) : Region`、`+ createPortal(player : Player) : Portable`、`+ createStage(f : Floor) : Stage`。
  - `BaseFloorAbstractFactory` 實作它，並 `<<create>>` `BaseRegion`、`BasePortal`、`BaseStage`；三個 Base 工廠實作合併成這一個，產品族以前綴 `Base` 表示。
  - `Floor` 以關聯（多重性 `1`）持有 `FloorAbstractFactory`；`BaseRegion` 的 note 為 `stage = factory.createStage(floor)`。
  - 與工廠方法版本相比，`createPortal(p1, p2) : Portal` 改為 `createPortal(player : Player) : Portable`。

## 常見搭配與分界
- 與工廠方法：產品之間不需要一致 → 各自一個工廠介面（工廠方法＋組合取代繼承）；產品之間必須一致 → 合併成抽象工廠。
- 抽象工廠通常接在工廠方法之後出現，所以套用模式後要再找一次 Force。
