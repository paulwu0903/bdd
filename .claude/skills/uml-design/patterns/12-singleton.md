---
id: "12"
name: 單體模式
english: Singleton
forces:
  - {key: F1, name: 創建成本}
  - {key: F2, name: 資源同步}
  - {key: F3, name: 創建管控}
min: 2
required: [創建管控]
---
# 12 單體模式（Singleton）

## Context
你不希望某一個 Context 類別能多次**創建**，但有許多位 Clients 依賴著他，而你不信任這些 Clients 會遵守 Context 類別的使用規範。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 創建成本（Creation Cost） | 此類別的創建過程的成本十分昂貴。（創建過程耗時長 or 記憶體消耗量大） | — |
| F2 | 資源同步（Resource Synchronization） | 此類別所封裝的某一項資源的存取必須同步，不允許多位 Clients 同時存取，否則會有不可預期的後果。 | — |
| F3 | 創建管控（Instantiation Control） | 此類別有多位 Clients 存在且我們必須想辦法阻止多位 Clients 重複創建此類別，以此來節省成本或是同步存取。 | — |

- 三個 Force 圖中皆未命名，名稱由 Claude 依命名規則擬定。

## Problem
如何強制讓所有 Clients 都依賴相同的 Context 物件，所以我們能避免昂貴的創建過程或是非預期的後果？

## 成立門檻
3 個 Force 中至少 2 個成立，**且其中一個必須是 F3（創建管控）**，也就是 F3 ＋（F1 或 F2）。比預設嚴格。

- 使用者原話：「單體模式被稱為反模式…基本上就是遵循有出現上面說的 forces 才套，因為單體模式有全域變數的缺點，所以不能因為方便就套」。
- F1＋F2 但沒有 F3：建立的地方集中可控（例如入口 Main 或組裝處），只需在該處建立一次，再以建構子注入給需要的類別。同樣只有一個實體，但沒有全域變數的缺點。不套單體。
- 只有 F3：未達門檻，不套。

## Form
```plantuml
@startuml
allowmixing
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
actor Client1
actor Client2
actor Client3
class Context #FFFFCC {
  {static} - instance : Context
  - <color:red><<create>> Context() : void</color>
  {static} + getInstance() : Context
}
note as Context_instance
  單體
end note
Context::instance .. Context_instance
Context_instance -[hidden]- Context
note as Context_getInstance
  return instance
end note
Context::getInstance .. Context_getInstance
Context_getInstance -[hidden]- Context
Client1 ..> Context
Client2 ..> Context
Client3 ..> Context
@enduml
```

## 套用規則
- 原文：「將該物件的所屬類別的建構子設定為私有存取權，開一個靜態單體屬性並提供 getInstance 靜態方法，讓 Client 永遠獲得同一個實體。」
- PlantUML 寫法：`{static}` 讓屬性與方法加底線；私有建構子以 `<color:red>` 顯示紅字。
- eager（宣告時直接呼叫私有建構子實例化）：寫在 `instance` 的 note，例如 `= new ChatBot()`，與 note「單體」並列。
- lazy（F1 成立且希望用到才建立）：`getInstance` 的 note 寫 `if instance == null: instance = new ChatBot()` / `return instance`。
- Client 對 Context 畫 `..>`（dependency），Problem note 標「→ 單體」。

## 版本選用
- eager 或 lazy：預設 eager（使用者口述的寫法）；F1 成立且希望用到才建立時改 lazy。

## 判斷訊號（推論，以實際需求驗證後修正）
- F1：需求或 note 出現載入模型、建立連線、讀取大檔、初始化 SDK 等高成本動作。
- F2：需求出現共享資源，例如同一個檔案、印表機、有速率限制的外部 API、硬體裝置，並且同時存取會出錯。
- F3：多個類別或多處程式各自 `new` 這個類別，而且無法統一管控建立點。
- 不可以「方便」為由：只是想在任何地方都拿得到某個物件（例如設定、logger），不構成 F1、F2、F3，應以依賴注入傳遞。

## 範例對照
- 初版：`Client`（actor）→ `ChatBot`（`+ chat(message : String) : String`），`ChatBot` ..> `Open AI's API`。
- 套用後（使用者口述，無圖）：「開一個靜態變數，把建構子設定成 private，然後宣告靜態變數就是直接呼叫私有建構子實例化。然後開一個 getInstance function 取得那個單一實體」：
  ```
  class ChatBot {
    {static} - instance : ChatBot
    - <color:red><<create>> ChatBot()</color>
    {static} + getInstance() : ChatBot
    + chat(message : String) : String
  }
  ```

## 常見搭配與分界
- 反模式：單體有全域變數的缺點（不明確的耦合關係、難以抽換），被稱為「不建議遵循的模式」（Anti-pattern）。
- 與依賴注入：其他模式把依賴注入給 Client；單體讓 Client 自己去拿（`getInstance`），方向相反，套用後依賴關係在圖上較不明顯。
- 與工廠方法：單體 F3 是「阻止」重複建立，工廠方法 F1 是「必須」重複建立，方向相反。
- 與代理人延遲載入型：代理人的核心是延後建立，單體 F1 的核心是不要重複建立。
