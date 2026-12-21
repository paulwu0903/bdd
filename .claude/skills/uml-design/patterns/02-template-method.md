---
id: "02"
name: 樣板方法
english: Template Method
forces:
  - {key: F1, name: 重複的程式碼}
  - {key: F2, name: 行為變動性}
  - {key: F3, name: 擴充維護成本}
min: 2
required: []
---
# 02 樣板方法（Template Method）

## Context
你的程式中有一組類似的行為。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 重複的程式碼（Code Duplication） | 這組類似的行為，使你撰寫著重複的程式碼。 | — |
| F2 | 行為變動性（Behavioral Variation） | 但是在這些重複的程式碼之中，又有一小部分是彼此不同的。 | — |
| F3 | 擴充維護成本（Extensibility & Maintainability） | 開發新的行為或功能時，被迫以撰寫重複程式再加以改寫的方式實作，擴充上十分吃力又不好維護。 | — |

- F3 圖中未標名稱，由使用者選定合併命名「擴充維護成本」，不與策略的擴充性、維護性共用。
- F2 不指定形式：此處的變動是「重複流程中的一小部分不同」。

## Problem
如何能在開發新的類似行為時，能只撰寫變動的程式部分就好了？

## 成立門檻
3 個 Force 中任 2 個以上成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
abstract class AbstractClass #DDF4FF {
  + templateMethod() : void
  + {abstract} step1() : void
  + {abstract} step2() : void
  + step3() : void
}
class ConcreteClass1 #DDFFDD {
  + step1() : void
  + step2() : void
}
class ConcreteClass2 #DDFFDD {
  + step1() : void
  + step2() : void
  + step3() : void
}
AbstractClass <|-- ConcreteClass1
AbstractClass <|-- ConcreteClass2
note as AbstractClass_templateMethod
  step1()
  ...
  step2()
  ...
  step3()
end note
AbstractClass::templateMethod .. AbstractClass_templateMethod
AbstractClass_templateMethod -[hidden]- AbstractClass
note as AbstractClass_step3
  掛鉤 (Hook)
end note
AbstractClass::step3 .. AbstractClass_step3
AbstractClass_step3 -[hidden]- AbstractClass
@enduml
```

## 套用規則
- 圖中原文：「解決方案：就是將重複的程式碼提取成父類別的樣板方法，將行為變動的部分交給子類別多型。」
- 使用者原話：「基本上就是你要先分辨哪些是重複的，哪些是不重複的，然後套用這邊的方式。」
- 步驟：
  1. 分辨：在相似行為的 pseudocode 中，逐行標出「重複」與「不重複（變動）」的部分。
  2. 提取：重複的部分提取成父類別（abstract class）的樣板方法，流程固定。
  3. 多型：變動的部分成為父類別的 step 方法，交給子類別覆寫；子類別以繼承取得樣板方法。
- 變動步驟分兩種：沒有預設的抽象方法（子類必須實作），以及有預設實作的 hook（子類可選擇覆寫）。
- 子類以繼承取得流程，沒有依賴注入。

## 版本選用
- 預設：繼承版（Form）。
- 行為變動性 ≥ 2 組（同一 Context 中有多組獨立變動的步驟）時，繼承會造成組合爆炸，改用組合取代繼承：「將每一組行為變動性，都先委派出去，之後再組合回來。」每組成為一個 `<<interface>>`，Context 改為具體類別以 association 持有並建構子注入，Context 方法的 note 改為依序呼叫各介面。

## 判斷訊號（推論，以實際需求驗證後修正）
- 兩個以上方法（或類別）的 pseudocode 流程幾乎相同，只有其中一兩個步驟不同。
- 初版只有一種做法時看不出 F1，要等需求出現第二種做法才看得出來。

## 範例對照
- 初版：`LanguageBasedGroupingStrategy.group(students)` 的 note：第一刀：程式語言專長／第二刀：人數（6人一組）／將合併人數不足的組別合併到已滿6人且相同程式語言專長的組別。
- 套用後：`<<interface>> GroupingStrategy`；abstract `CutBasedGroupingStrategy.group` 為樣板方法（note 以 `????` 標出變動處），`# cutBy(student) : object` 為抽象步驟，`# meetMergeCriteria(nonFullGroup, fullGroup) : boolean` 為 hook（預設 True）；`LanguageBasedGroupingStrategy`、`TimeSlotsBasedGroupingStrategy` 繼承並覆寫。

## 常見搭配與分界
- 與策略：範例外層是策略 interface，樣板方法實作其中一種策略。
- 與責任鏈：責任鏈各 Handler 的 `handle` 骨架重複，預設搭配樣板方法（見 03）。
- 與工廠方法：工廠方法是樣板方法的特殊形式，變動的是「創建出來的類別型態」（見 13）。
