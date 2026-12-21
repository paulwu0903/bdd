---
id: "10"
name: 複合模式
english: Composite
forces:
  - {key: F1, name: 高結構複雜度, form: 階層型}
  - {key: F2, name: 結構變動性}
  - {key: F3, name: 透明性}
min: 2
required: []
---
# 10 複合模式（Composite）

## Context
你正在維護一個組成樹狀結構的一群物件，並且 Client 依賴這群物件來實現他的意圖。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 高結構複雜度（High Structural Complexity）— 階層型 | 這一群物件組成了樹狀結構，其為能無限延展的階層關係。 | — |
| F2 | 結構變動性（Structural Variation） | 結構中的組成類別或是類別之間的關係可能會新增或改變。 | — |
| F3 | 透明性（Transparency） | 希望不讓結構本身的複雜度或是變動性影響到 Client 的程式，並且在結構變動或是擴充時，無需修改 Client 的既有程式碼——遵守 OCP。 | — |

- F1 與門面模式的 F1 為同一個 Force，門面為「不規律型」，本模式為「階層型」。
- F3 圖中未命名，Claude 命名，取自使用者所說的「透明度／agnostic」。

## Problem
如何讓樹狀結構有良好的擴充性？並且不讓 Client 受到樹狀結構複雜度和變動性的影響？

## 成立門檻
3 個 Force 中任 2 個成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Client #FFFFCC
abstract class Component #DDF4FF {
  + {abstract} operation() : void
}
class Leaf #DDFFDD {
  + operation() : void
}
class Composite #DDFFDD {
  + operation() : void
  + add(child : Component) : void
  + remove(child : Component) : void
  + get(index : int) : Component[0..1]
}
note as Composite_operation
  for (child in children) child.operation()
end note
Composite::operation .. Composite_operation
Composite_operation -[hidden]- Composite
Client --> Component
Component <|-- Leaf
Component <|-- Composite
Composite o--> "0..*" Component : - children
@enduml
```

- Form 中 `Leaf` 為樹葉節點、`Composite` 為複合節點，`children` 標「兒子」。
- `Composite.operation` 的 note 為 Claude 依範例 `sum up all item children's bytes()` 一般化（推論）。

## 套用規則
- 原文：「萃取出一個抽象的 Component 類別，來同時表達樹葉節點和複合節點！」
- Composite 的 `operation` note 要寫出遞迴：對所有 children 呼叫同一操作並彙總，例如 `sum up all item children's bytes()`。
- 整體與部分的關係依生命週期選擇（推論）：刪除整體時部分一起刪除用 composition（範例的實心菱形），否則用 aggregation（Form 的空心菱形）。
- `- parent` 反向參照只在需求需要往上走時才畫，例如 `cd ..`、完整路徑；畫了就加 note「只有 Root 可以沒有 Parent」（推論）。

## 版本選用
- 使用者原話：「複合模式套完可能會有考量，就是透明度或稱 agnostic 與操作安全性衝突」。

| 版本 | 結構 | 優點 | 代價 |
|---|---|---|---|
| **安全性優先（預設）** | `Component` 只有 `operation()`；`add`／`remove`／`get` 只在 `Composite` | 型別安全，不可能對 Leaf 呼叫 add | Client 要改結構時，必須知道 Composite 的存在（較不 agnostic） |
| 透明性優先 | `Component` 宣告 `operation`／`add`／`remove`／`get`；`Leaf` 的後三者以紅字標 `<<unsupported>>` | Client 完全只認 Component（agnostic） | 對 Leaf 呼叫 add 要到執行期才失敗 |

- 使用者確認：安全性版本較不 agnostic、但操作安全性好 ——「對，理解沒錯」。
- 選用標準（Claude 擬定）：
  1. Client 有沒有**一般化地修改結構**的需求，也就是在不知道節點種類的情況下 add 或 remove，例如通用的樹狀編輯器、拖放搬移節點。有 → 透明性優先；沒有 → 安全性優先。
  2. 預設安全性優先，與範例套用後的圖相同，符合「剛剛好」。
  3. 選了透明性時，Leaf 的結構操作一律標紅字 `<<unsupported>>`，並在 Problem note 註明「複合（透明性）」。

## 判斷訊號（推論，以實際需求驗證後修正）
- 一個容器類別對兩種（以上）元素各有一套平行的方法，例如 `addDirectory`／`addFile`、`getDirectory`／`getFile`。
- 彙總操作要分別對每種元素加總，例如 `totalBytes` 要加總 file 的 `bytes()` 與 directory 的 `totalBytes()`。
- 容器類別有自我包含的關聯（Directory 內有 Directory）。

## 範例對照
- 初版：
  - `CLI`（`+ start()`）持有 `- current : Directory`，並依賴 `File`。
  - `Directory`：`- name : String {A-Za-z0-9.-_}`、`addDirectory`、`addFile`、`getDirectory : Directory[0..1]`、`getFile : File[0..1]`、`totalBytes() : long`（note：total all file's bytes() + total all directory's totalBytes()）。
  - `Directory` 以 composition 包含 `Directory` 與 `File`（`0..*`，`- parent`），note「只有 Root 可以沒有 Parent」。
  - `File`：`- name`、`- content : byte[*]`、`+ bytes() : long`（note：`content.length`）。
- 套用後（安全性版本）：
  - 抽象 `Item`：`- name {A-Za-z0-9.-_}`、abstract `+ bytes() : long`。
  - `File` 繼承 `Item`：`- content : byte[*]`、`bytes()`。
  - `Directory` 繼承 `Item`：`+ addItem(item : Item)`、`+ getItem(name : String) : Item[0..1]`、`+ bytes()`（note：sum up all item children's bytes()）。
  - `Directory` 以 composition 持有 `- children 0..*`，保留 `- parent` 與 root note。
  - `CLI` 依賴 `Item`（print size），並持有 `- current : Directory`。

## 常見搭配與分界
- 與樣板方法、責任鏈：都有「子類別覆寫同一個抽象方法」的結構；複合多了自我包含的 `children` 關聯，形成遞迴。
- 與門面：兩者 F1 都是高結構複雜度，門面為不規律型（許多介面彼此依賴），複合為階層型（樹狀）。
