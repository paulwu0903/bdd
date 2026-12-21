---
id: "08"
name: 轉接器模式
english: Adapter
forces:
  - {key: F1, name: 自定義介面依賴}
  - {key: F2, name: 相容性}
  - {key: F3, name: 重用性}
min: 2
required: []
---
# 08 轉接器模式（Adapter）

## Context
Client 定義了一個介面來表達某意圖，但實際上實現此意圖的卻是另外一個獨立介面。

- 範例背景（使用者原話）：「範例的背景是同事和自己合作開發，然後同事開發完不許你改他程式！」這正是 F2「此另一介面不允許 Client 修改」的來源。

## Forces
| 編號 | 名稱 | 說明（圖中原文） | 關鍵句型 |
|---|---|---|---|
| F1 | 自定義介面依賴（Client-Owned Interface） | Client 依賴了自己定義的介面。 | — |
| F2 | 相容性（Compatibility） | 但實現 Client 意圖的是另一個獨立介面，此另一介面不允許 Client 修改、可能會變動且本身不相容於 Client 定義的介面。 | — |
| F3 | 重用性（Reusability） | 你希望能夠重複利用此另一介面來實現 Client 的意圖，但又毫不影響 Client 原先定義的介面。 | — |

- F1、F3 名稱為 Claude 命名，使用者確認：「名稱可以」。

## Problem
如何利用另一介面的能力去實現 Client 所定義的介面？

## 成立門檻
3 個 Force 中任 2 個成立。

## Form
```plantuml
@startuml
allowmixing
skinparam classAttributeIconSize 0
skinparam noteBackgroundColor #FFCCCC
actor Client
interface Target #DDF4FF {
  + request() : void
}
class Adapter #DDFFDD {
  + request() : void
}
interface Adaptee #EEEEEE {
  + specificRequest() : void
}
note as Adapter_request
  adaptee.specificRequest()
end note
Adapter::request .. Adapter_request
Adapter_request -[hidden]- Adapter
Client --> Target
Target <|.. Adapter
Adapter --> Adaptee
@enduml
```

## 套用規則
- 原文：「宣告一個 Adapter 類別，讓 Adapter 實作 Client 定義的 Target 介面，並將 Client 的 request 委派給 Adaptee。」
- 依賴注入：Adaptee 預設以建構子注入，例如 `+ <<create>> SuperVocabCrawlerAdapter(crawler : SuperVocabCrawler)`，關係畫成 association；只有需求指定由 Adapter 自己建立 Adaptee 時，才畫 composition。
- 型別轉換寫在 Adapter 的私有輔助方法，圖上列出，例如 `- convert(superWord : SuperWORD) : Word`，並加 note 說明欄位對應。
- 不可修改的類別（Adaptee 與它的資料型別）用灰色 `#EEEEEE`，表示「外部、不可改」。
- Client、Target 與 Client 既有的資料類別都不變，對應 F3「毫不影響 Client 原先定義的介面」。

## 版本選用
無。

## 判斷訊號（推論，以實際需求驗證後修正）
- Client 已經依賴自己定義的 interface。
- 需求要用的現成能力來自他人或第三方，而且不能改（「別人的程式、第三方套件、舊系統、不能改」）；簽名或資料型別對不上，例如 `crawl(spelling) : SuperWORD` 對 `lookup(wordSpelling) : Word`。
- 同時具備以上兩點才成立。

## 範例對照
- 初版：
  - `VocabLookupCLI` 依賴 `<<interface>> VocabDictionary`（`+ lookup(wordSpelling : String) : Word`），note 為讀入拼寫、查字、印出定義的迴圈。
  - 原圖誤植 `loopup`，應為 `lookup`。
  - `Word` 以限定關聯 `[part : PartOfSpeech]` 連到 `<<value>> Definition`（多重性 `*`）；`<<enum>> PartOfSpeech`。
- 套用後：
  - 同事的 `SuperVocabCrawler`（`+ crawl(spelling : String) : SuperWORD`）與 `SuperWORD` 為灰色、不可修改。
  - 新增 `SuperVocabCrawlerAdapter` 實作 `VocabDictionary`，持有 `- crawler`。
  - `lookup` 的 note：`superWord = crawler.crawl(wordSpelling)` / `word = convert(superWord)` / `return word`。
  - `VocabLookupCLI`、`VocabDictionary`、`Word`、`Definition`、`PartOfSpeech` 都不變。

## 常見搭配與分界
- 與門面：門面是簡化多個介面，提供新的入口；轉接器是把一個既有介面轉成 Client 已定義的介面，不新增入口。
- 與代理人：轉接器的介面不同，需要轉換；代理人的介面相同，只控制存取。
- 灰色的意義：轉接器的灰色是「外部、不可改」，門面的灰色是「內部、Client 不需知道」。
