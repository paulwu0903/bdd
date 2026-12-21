---
name: uml-design
description: 要依規格或需求（spec.md、feature 檔、plan.md 或對話中的需求描述）設計物件導向架構（含由 system-analysis 委派，負責 `後端端點` 的內部設計），先畫出直觀 class diagram，再找出 Forces 形成 Problem、套用剛剛好的設計模式，產出看得出推導過程、各 class 職責與各方法行為的 PlantUML 圖與設計報告，把最終架構寫入 `specs/truth/architecture/backend/`，並交出契約缺口與需保存的狀態，讓人在產生程式碼前看懂架構時，必須使用此 skill。
compatibility: Requires Python >=3.11 and uv
---

# SOP

## Phase 1 -- 讀取需求
1. READ 讀取呼叫者傳入或使用者指定的需求來源與產出目錄：由 system-analysis 委派時，需求來源為 plan 目錄的 spec.md（含既有需求異動）、`features/acceptance/`、plan.md 系統介面盤點中端點類型為 `後端端點` 的介面、truth-delta.md 的 contracts 段、`specs/truth/contracts/` 的契約與 `specs/truth/techstack.md`，產出目錄為 `<plan>/uml/`；單獨使用時需求來源可為 spec.md、feature 檔、plan.md 或對話中的需求描述，未指定時向使用者取得，未指定產出目錄時，需求來源在 `specs/plans/<NNN>-*/` 內則取 `<plan>/uml/`，否則向使用者取得。
2. WRITE 由 system-analysis 委派而 plan.md 沒有任何 `後端端點` 介面時，向呼叫者回報「本 plan 無架構異動」並結束。
3. READ 讀取現行架構 `specs/truth/architecture/backend/design-class.puml`；不存在而後端已有程式時，讀取本次介面會碰到的既有程式；兩者都沒有時視為首次設計。

## Phase 2 -- 直觀建模
1. THINK 依 `rules/直觀建模-規範.md` 從需求拆出 class、屬性、方法、關係與 package，不套用任何設計模式，需求中的變化點留在方法的 pseudocode 中；有現行架構時以它為底，既有 class 原樣保留，只把本次需求以直觀方式加上；沒有現行架構但有既有程式時，以本次會碰到的既有 class 與其直接合作者為底；有契約時每個本次新增或修改的 operation 都對應一個入口方法。
2. THINK 依 `rules/Note-規範.md` 為每個 class 定出職責 note，為每個含邏輯的方法寫出 pseudocode note。
3. WRITE 需求有缺漏或矛盾而必須假設時，記下假設內容與依據，不中斷建模。
4. WRITE 複製 `templates/class-diagram.puml` 並參照 `templates/class-diagram.example.puml` 改寫填位符號，寫入 `<產出目錄>/01-intuitive-class.puml`。

## Phase 3 -- 找出 Forces 與 Problem
1. READ 讀取 Force 目錄 `${CLAUDE_SKILL_DIR}/patterns/forces.md`，取得每個 Force 的標準名稱、形式、關鍵句型與判斷訊號。
2. THINK 依 `rules/Force-規範.md` 逐一比對直觀圖的 class、方法 note 與需求，找出成立的 Force 並填好關鍵句型，合併核心相同的 Force，把 Force 分組成 Problem。
3. DELEGATE 以 uv run 對每個 Force 組各執行一次 `${CLAUDE_SKILL_DIR}/scripts/match_patterns.py --catalog ${CLAUDE_SKILL_DIR}/patterns --forces <Force 名稱[:形式]...>`，取得每個相關模式的門檻判定（命中、缺少、是否達門檻）與達門檻模式的整張模式卡。
4. THINK 對達門檻的模式比對模式卡的 Context 與判斷訊號，判定要套的模式；未達門檻或 Context 不符者記為「未套用」並保留原因。
5. WRITE 複製 `templates/forces-diagram.puml` 並參照 `templates/forces-diagram.example.puml` 改寫填位符號，寫入 `<產出目錄>/02-forces.puml`。

## Phase 4 -- 畫狀態機（只在套用狀態模式時）
1. WRITE 複製 `templates/state-machine.puml` 並參照 `templates/state-machine.example.puml` 改寫填位符號，依屬性值域列出狀態、事件、guard 與 entry／exit，寫入 `<產出目錄>/03-state-machine.puml`；沒有套用狀態模式則略過。

## Phase 5 -- 套用設計模式
1. THINK 依 `rules/模式套用-規範.md` 與模式卡的 Form、套用規則、版本選用，把每個成立的 Problem 改寫成套用後的類別、關係與 note。
2. THINK 依 `rules/模組層級-規範.md` 檢查 package 劃分、抽象的位置與 package 間的依賴方向，並標出各 package 的穩定層級。
3. THINK 以套用後的類別再依 Phase 3 第 2 至 4 步找一次 Force；出現新 Problem 則回到本 Phase 第 1 步，直到沒有新 Problem。
4. WRITE 複製 `templates/design-class.puml` 並參照 `templates/design-class.example.puml` 改寫填位符號，寫入 `<產出目錄>/04-design-class.puml`。

## Phase 6 -- 驗證圖檔
1. DELEGATE 對產出目錄內每個 .puml 執行 `plantuml -tsvg <檔案>` 與 `PLANTUML_LIMIT_SIZE=16384 plantuml -tpng <檔案>`，取得語法錯誤或 SVG、PNG 圖檔。
2. DELEGATE 以 uv run 對 `01-intuitive-class.puml` 與 `04-design-class.puml` 各執行一次 `${CLAUDE_SKILL_DIR}/scripts/note_coverage.py --puml <檔案>`，取得沒有職責 note 的 class、沒有 note 的方法，以及指向不存在的 class 或方法的 note。
3. DELEGATE 需求來源有契約時，以 uv run 執行 `${CLAUDE_SKILL_DIR}/scripts/api_coverage.py --puml <產出目錄>/04-design-class.puml --delta <plan>/truth-delta.md --openapi specs/truth/contracts/openapi.yaml [--openapi specs/truth/contracts/asyncapi.yaml]`，取得本次新增或修改卻沒有入口方法的 operation、已刪除卻仍被引用的 operation，以及契約中不存在的 operation；沒有契約則略過。
4. WRITE 依第 1 至 3 步的結果修正 .puml 並重跑第 1 至 3 步，直到沒有語法錯誤、沒有指向錯誤的 note、沒有缺入口方法或引用錯誤的 operation，且缺 note 的方法都是 Phase 2 第 2 步允許省略的抽象方法。

## Phase 7 -- 標示本次異動
1. DELEGATE 以 uv run 對 `01-intuitive-class.puml` 與 `04-design-class.puml` 各執行一次 `${CLAUDE_SKILL_DIR}/scripts/arch_diff.py --puml <檔案> --base-ref <truth-delta 的 Base commit> --clean-out <檔案去掉 .puml>.clean.puml`（產出目錄不在 plan 內時，以 `--base-file <現行架構檔>` 取代 `--base-ref`），先保留一份未標示的版本，再依現行架構比對出新增、修改、刪除的 class、成員與關係，把異動樣式與圖例寫回原檔，並輸出異動清單；沒有現行架構時不標示。
2. DELEGATE 對標示後的兩個檔案重跑 `plantuml -tsvg` 與 `PLANTUML_LIMIT_SIZE=16384 plantuml -tpng`，取得更新後的圖檔。

## Phase 8 -- 產出設計報告
1. DELEGATE 以 uv run 執行 `${CLAUDE_SKILL_DIR}/scripts/class_table.py --puml <產出目錄>/04-design-class.clean.puml`，取得每個 class 的角色、職責 note 與每個方法的 pseudocode，輸出 Markdown 表格。
2. THINK 依 `rules/交接-規範.md` 比對需求、契約與 `04-design-class.clean.puml`，列出需求要求而契約沒有表達的契約缺口，以及各 class 跨請求需保存的狀態；需求來源沒有契約時契約缺口寫「無契約」。
3. WRITE 複製 `templates/design-report.md` 並參照 `templates/design-report.example.md` 改寫填位符號，嵌入各 SVG、Force 與 Problem 推導表、未套用清單、模組層級檢查結果、Phase 7 的異動清單、第 2 步的契約缺口與需保存的狀態，以及第 1 步的表格，寫入 `<產出目錄>/design.md`。

## Phase 9 -- 更新 truth 架構圖（產出目錄在 plan 內才執行）
1. WRITE 有契約缺口時停止：由 system-analysis 委派時把缺口清單回報給呼叫端，由其重新委派 api-plan 補上後從 Phase 1 重跑；單獨使用時向使用者回報缺口並請其交給 /api-plan 補上；沒有缺口則略過。
2. DELEGATE Phase 7 的異動清單有修改或刪除時，交給 truth-delta 判定影響，傳入這些 class 與成員；取得需先拍板的高影響項目時，由 system-analysis 委派的情境下回傳給呼叫端轉問，單獨使用時交給 clarify 取得使用者拍板，拍板後才繼續。
3. WRITE 把 `04-design-class.clean.puml` 寫入 `specs/truth/architecture/backend/design-class.puml`，並執行 `plantuml -tsvg` 產出 SVG；truth 版不含 Force、Problem 與異動標示。
4. DELEGATE 交給 truth-delta 記錄 architecture 段落，依據檔為 `<產出目錄>/design.md`。
5. WRITE 回報 design.md 與各圖檔路徑、套用的模式與未套用的 Problem、本次異動數、需保存的狀態、Phase 2 第 3 步記下的假設；由 system-analysis 委派時回報給呼叫端，由其在回檢後交給使用者審閱；單獨使用時請使用者審閱架構，並提示需保存的狀態交給 /data-plan。
