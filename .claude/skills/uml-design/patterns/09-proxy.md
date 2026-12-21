---
id: "09"
name: 代理人模式
english: Proxy
forces:
  - {key: F1, name: 實體依賴}
  - {key: F2, name: 存取控制}
  - {key: F3, name: 非侵入性}
min: 2
required: []
---
# 09 代理人模式（Proxy）

## Context
Client 為了實現某意圖，依賴著某一介面。有一個類別實作著此介面，並且實現了 Client 的意圖。但是你想要控制 Client 對此類別實體的存取。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 實體依賴（Subject Dependency） | Client 必須依賴實作此介面的實體。 | — |
| F2 | 存取控制（Access Control）— 延遲載入型 | 你想要控制 Client 對此實體的存取。 | 「在 ____（Client）透過 ____（介面）使用 ____（實體）時，____（實體）的建立或初始化成本很高（好比 ____），我們希望延遲到 ____（第一次呼叫某操作）時才真正建立它。」 |
| F2 | 存取控制（Access Control）— 權限型 | 同上 | 「在 ____（Client）存取 ____（實體）的 ____（操作）之前，必須先檢查 ____（權限、角色或版本），好比在 ____（條件）下才允許存取，否則 ____（拋出例外或拒絕）。」 |
| F2 | 存取控制（Access Control）— 遠端型 | 同上 | 「____（實體）實際位於 ____（另一個服務、程序或機器），我們希望 ____（Client）能像呼叫本地物件一樣呼叫 ____（操作），而連線、序列化與網路錯誤等細節不外露給 Client。」 |
| F3 | 非侵入性（Non-Intrusiveness） | 不想要修改既有的程式碼。 | — |

- 範例延伸的 Force4（屬於 F2 權限型）：「在免費版本中，程式必須在存取 SuperExpenseTrackingSystem 的 exportCSV 操作之前拋出例外來中斷存取。」
- 三種形式的 F1、F3 都相同，只有 F2 的內容不同。一個 Proxy 可以同時有多種形式，例如範例的「延遲載入＋權限」。

## Problem
如何在不改變既有程式的前提下，控制 Client 對某一實體的存取？

## 成立門檻
3 個 Force 中任 2 個成立。

## Form
```plantuml
@startuml
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
class Client #FFFFCC
interface Subject #DDF4FF {
  + request() : void
}
class RealSubject #EEEEEE {
  + request() : void
}
class Proxy #DDFFDD {
  + request() : void
}
note as Assembly
  new Client(new Proxy(new RealSubject))
end note
Client --> Subject
Subject <|.. RealSubject
Subject <|.. Proxy
Proxy --> RealSubject
@enduml
```

## 套用規則
- 原文：「宣告一個 Proxy 類別，將 Proxy 依賴注入至 Client 中，Client 只能和 Proxy 互動，而 Proxy 會幫忙存取此物件。」
- 組裝方式：`new Client(new Proxy(new RealSubject))`，Proxy 以建構子注入 Client。
- 延遲載入型：Proxy 對 RealSubject 畫 aggregation、多重性 `0..1`（例如 role `- super`），由 Proxy 在第一次呼叫時自己建立 RealSubject；每個操作的 note 形如 `if (super == null) init super` / `return super.getExpenses()`。
- 權限型：不支援的操作以紅字標 `<<unsupported>>`，例如 `+ <color:red><<unsupported>> exportCSV(filename : String) : void</color>`。
- 被代理的既有實體改為灰色。
- 命名：「形式＋原類別名＋Proxy」，例如 `VirtualSuperExpenseTrackingSystemProxy`、`TrialVersionSuperExpenseTrackingSystemProxy`。

## 版本選用
- 依 F2 形式選 Proxy 種類：延遲載入型 → Virtual Proxy、權限型 → Protection Proxy、遠端型 → Remote Proxy。
- 多種存取控制同時出現時，**預設用繼承疊加**，照範例 `TrialVersion...Proxy` 繼承 `Virtual...Proxy`，只覆寫受限的操作。
  - 使用者原話：「依範例感覺 pro, 免費版都會一起出現啊！所以那樣沒問題呀？」
  - 理由：需求中各形式是固定一起出現的組合，用繼承剛剛好，結構貼近 Form。
- 例外：只有需求明確要求「多種存取控制可自由搭配、抽換順序」時，才改用多層包裝（外層 Proxy 指向 Subject 介面），並在 Problem note 註明「代理人（多層疊加）」。多層包裝在結構上趨近裝飾者模式，看圖容易誤認，因此不作預設。

## 判斷訊號（推論，以實際需求驗證後修正）
| 形式 | 初版或需求中的線索 |
|---|---|
| 延遲載入型 | 建構或 `init` 的 note 寫著大量載入（檔案、資料庫、網路），但不是每次執行都會用到 |
| 權限型 | 需求出現免費版／付費版、角色、登入、權限、配額，而且限制落在**既有實體的某些操作**上 |
| 遠端型 | 實體由另一個服務、API、RPC 或另一個程序提供，Client 端卻希望用本地介面呼叫 |

- 注意：權限檢查如果是需求本身的業務規則（例如「付費會員才能下單」），應寫在業務類別裡；只有「在不改既有實體的前提下，對它外加限制」才是 F2。

## 範例對照
- 初版：
  - `ExpenseTrackingCLI` 依賴 `<<interface>> ExpenseTrackingSystem`（`getExpenses`、`addExpense`、`editExpense`、`exportCSV`）。
  - `SuperExpenseTrackingSystem` 實作它，`+ <<create>> init() : void` 的 note 為 load all expense records。
- 套用後（延遲載入）：
  - `SuperExpenseTrackingSystem` 改為灰色。
  - `VirtualSuperExpenseTrackingSystemProxy` 實作 `ExpenseTrackingSystem`，以 aggregation `0..1`、role `- super` 持有它；每個操作的 note 為「super 為 null 就 init，再委派」。
- 套用後（加上免費版）：
  - `TrialVersionSuperExpenseTrackingSystemProxy` 繼承 `VirtualSuperExpenseTrackingSystemProxy`，只覆寫紅字的 `<<unsupported>> exportCSV(filename : String) : void`。

## 常見搭配與分界
- 與轉接器：轉接器的介面不同，需要轉換；代理人的 Proxy 與 RealSubject 實作同一個介面，只控制存取。
- 與門面：門面是簡化多個介面；代理人是控制單一實體。
- 與裝飾者：多層包裝的代理人結構近似裝飾者，所以預設用繼承疊加。
