---
id: "04"
name: 觀察者模式
english: Observer
forces:
  - {key: F1, name: 行為變動性, form: 響應式}
  - {key: F2, name: 系統彈性}
min: 2
required: []
---
# 04 觀察者模式（Observer）

## Context
你的程式中存在多道響應式行為（Reactive Behaviors），響應著某個物件的狀態改變。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 行為變動性（響應式）＝響應式行為變動性（Reactive Behavioral Variation，Rx-BV） | 程式中存在著這些響應式行為。 | 當於 ____（某一類別）中發生 ____（完成某段行為，形成一個帶有結果的事件）後，____（多個其他類別）都需要執行一些行為來響應此事件，好比 ____（舉例某類別 A 須響應的處理）或是 ____（舉例某類別 B 須響應的處理），且未來會持續擴充新的須響應此事件處理的類別。 |
| F2 | 系統彈性（Flexibility） | 你希望系統能夠有彈性地擴充新的響應式行為，或是刪除既有的響應式行為，而完全無需改寫既有類別中的程式碼，遵守 OCP。 | — |

- F1 定義（使用者補充）：「當某個事件發生時，會引起多個觀察者類別同時做出響應，這些響應時的行為不同」，而且未來還可能持續新增新的「響應者」。
- F2 與 03 責任鏈 F3、05 指令 F3 合併為「系統彈性」；本模式新增或移除的對象是「響應式行為」。

## Problem
如何有彈性地擴充新的響應式行為，或是刪除既有的響應式行為？

## 成立門檻
只有 2 個 Force，2 個都須成立。

## Form
Pull 版：

```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
interface Observer #DDF4FF {
  + {abstract} update() : void
}
class ConcreteSubject #FFFFCC {
  - state
  + register(o : Observer) : void
  + unregister(o : Observer) : void
  + notify() : void
  + getState()
}
class ConcreteObserver #DDFFDD {
  + <<create>> ConcreteObserver(subject : ConcreteSubject)
  + update() : void
}
class ConcreteObserver2 #DDFFDD {
  + <<create>> ConcreteObserver2(subject : ConcreteSubject)
  + update() : void
}
ConcreteSubject --> "0..*" Observer : - observers
Observer <|.. ConcreteObserver
Observer <|.. ConcreteObserver2
ConcreteObserver -[#HotPink]-> ConcreteSubject : - subject\npull ▶
ConcreteObserver2 -[#HotPink]-> ConcreteSubject : - subject\npull ▶
note as ConcreteSubject_notify
  for all o in observers { o.update() }
end note
ConcreteSubject::notify .. ConcreteSubject_notify
ConcreteSubject_notify -[hidden]- ConcreteSubject
note as ConcreteObserver_update
  state = subject.getState()
  // react to the new state
end note
ConcreteObserver::update .. ConcreteObserver_update
ConcreteObserver_update -[hidden]- ConcreteObserver
@enduml
```

Push 版：

```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
interface Observer #DDF4FF {
  + {abstract} update(state) : void
}
class ConcreteSubject #FFFFCC {
  - state
  + register(o : Observer) : void
  + unregister(o : Observer) : void
  + notify() : void
}
class ConcreteObserver #DDFFDD {
  + update(state) : void
}
class ConcreteObserver2 #DDFFDD {
  + update(state) : void
}
ConcreteSubject --> "0..*" Observer : - observers
Observer <|.. ConcreteObserver
Observer <|.. ConcreteObserver2
note as ConcreteSubject_notify
  for all o in observers { o.update(state) }
end note
ConcreteSubject::notify .. ConcreteSubject_notify
ConcreteSubject_notify -[hidden]- ConcreteSubject
note as ConcreteObserver_update
  // react to new state
end note
ConcreteObserver::update .. ConcreteObserver_update
ConcreteObserver_update -[hidden]- ConcreteObserver
@enduml
```

## 套用規則
- 依賴反轉之重構三步驟＋依賴注入（DI），與策略、責任鏈相同。
- 注入方式（依「根據需求你可以用覺得最適合彈性最高的，預設就用建構子」）：
  - Subject 的 `observers`：以方法注入（`register`／`unregister`）。執行期要能增刪響應式行為，正是 F2，所以不用建構子。
  - Pull 版 Observer 的 `subject`：建構子注入，例如 `<<create>> StudentLanguageBarChart(dataFile : StudentDataFile)`。

## 版本選用
使用者原話：「观察者模式有 push 跟 pull 这2个版本…你要自己决定在我的需求里面用哪个版本，你可以写一个标准。当然，有时候 pull 跟 push 会一起用嘛…即使你用 push 的方式，可能有些的实作类别你还是会需要额外的资讯，那就会 push 跟 pull 同时存在。」

判斷步驟（Claude 擬定，使用者授權）：
1. 列出每個 ConcreteObserver 的 `update` pseudocode 需要從 Subject 拿哪些資料。
2. 取所有 Observer 都需要的資料（交集）：

   | 情況 | 選擇 |
   |---|---|
   | 所有 Observer 需要的資料相同，且資料量小 | **Push**：`update(資料)` |
   | 交集是空的，或每個 Observer 需要的資料差異很大 | **Pull**：`update()`，各 Observer 持有 `subject` 自己去拿 |
   | 有交集，但部分 Observer 還需要額外資料 | **Push + Pull**：push 交集，需要額外資料的 Observer 另外持有 `subject` 去 pull |
3. 偏向 Pull：資料很大或計算成本高，且不是每個 Observer 每次都用得到；預期之後新增的 Observer 會需要現在沒有的資料（`update` 的簽名不用跟著改，符合 F2 的 OCP）。
4. 偏向 Push：希望 Observer 不依賴具體 Subject（例如可以重用在不同 Subject）；Subject 知道「改了什麼」（例如 diff 或事件種類），Observer 不必自己比對。

圖上畫法：
- Push：`update(參數名 : 型別)`；`notify` 的 note 寫 `o.update(state)`。
- Pull：`update()`；Observer → ConcreteSubject 關聯，role `- subject`，標「pull ▶」；`update` 的 note 第一行寫 `x = subject.getX()`。
- Push + Pull：`update(交集資料)`，只有需要額外資料的 Observer 畫回指 subject 的 pull 線，其 note 寫額外 `getX()` 的那一行。
- 選了哪一版，在 Problem note 的模式標註後註明，例如「→ 觀察者模式（push + pull）」。

## 判斷訊號（推論，以實際需求驗證後修正）
- 某個方法（例如 `notify`）沒有分支，而是逐一呼叫多個具體類別的不同方法（例如 `renderBarChart`、`renderPieChart`），且 Subject 直接持有這些具體類別：狀態改變時要觸發多道反應，全部都要執行。
- F2：需求提到之後要新增或移除響應者（例如新增備份）。

## 範例對照
- 初版：`StudentDataFile.notify()` 的 note 為 `languageBarChart.renderBarChart()` / `jobTitlePieChart.renderPieChart()`，直接持有 `StudentLanguageBarChart`、`StudentJobTitlePieChart`。
- 套用後：`<<interface>> StudentDataFileObserver.update()`；`StudentDataFile` → `0..*` `- observers`，`notify` note：`for all o in observers { o.update() }`；長條圖、圓餅圖與新增的 `StudentDataFileBackup` 實作 `update()`，各持有 `- dataFile`（pull 版），例如 note：`students = dataFile.getStudents()` / `render the bar chart from students data`。
- 依上方標準，三個 Observer 都只需要 `students`，應選 Push；範例選 Pull 可能是為了讓 `update()` 的簽名穩定，範例沒有明說理由（推論）。

## 常見搭配與分界
- 與責任鏈：責任鏈一個需求只由一個 Handler 處理；觀察者是一次狀態改變，所有 Observer 都會反應。
- 與指令：觀察者是一個事件觸發所有反應；指令是一個操作只觸發它綁定的那一道指令。
