---
name: uml-design
description: 在 /bdd refactor 階段測試已全綠、要判斷剛寫好的後端程式需不需要套設計模式，以及套完後要核對設計與程式是否一致時（由 bdd 委派），或使用者要看現有程式的 class 架構、要對指定的程式檢查設計模式時，必須使用此 skill。它從現有程式找出 Forces，2 個以上才形成 Problem、才套剛剛好的設計模式，產出看得出推導過程的 PlantUML 圖、設計報告與逐步的重構步驟；不分析任何端點的系統介面，不修改程式碼，也不修改 `specs/truth/`。
compatibility: Requires Python >=3.11 and uv
---

# SOP

## Phase 1 -- 確認動作與讀取程式
1. READ 讀取呼叫者傳入的動作與參數：判斷為 plan 目錄、範疇與本範疇動到的產品檔及其中的 class、方法；核對為設計目錄、每個 Problem 的套用結果與實際新增或修改的產品檔；看架構為要看的程式與產出目錄。由 bdd 委派時全程不向使用者提問，程式與需求都沒有答案的事項自行裁決並列入回報；使用者直接呼叫而缺少參數時向使用者取得。
2. THINK 依動作決定路線：判斷走本 Phase 其餘步驟與 Phase 2 至 Phase 7；核對只走 Phase 8；看架構走本 Phase 第 3 步、Phase 3 第 1 至 3 步、Phase 5 第 1 至 3 步，再以 Phase 7 第 1 步的指令改讀 `01-current-class.puml` 列出職責表，回報圖檔路徑與職責表後結束。
3. READ 讀取傳入的產品檔全文，以及它們直接呼叫、持有、建立的模組與呼叫它們的模組；還沒有任何程式時停止，回報本 skill 只處理已寫出的程式。
4. READ 讀取需求依據：`specs/truth/requirements.md`、plan 目錄的 spec.md 與範疇的 feature 檔。
5. READ 讀取 `<plan 目錄>/uml/` 下範疇與本次相同的 design.md，沒有則繼續：狀態為「規劃中」時（上一次重構中斷）沿用該設計，依現有程式把已做完的重構步驟標為「已套用」，直接到 Phase 7 第 3 步回報其餘步驟；其他狀態時照常判斷，但其中已撤回的 Problem 記為「未套用」並沿用原因，不重試。

## Phase 2 -- 從現有程式找出 Forces 與 Problem
1. READ 讀取 Force 目錄 `${CLAUDE_SKILL_DIR}/patterns/forces.md`，取得每個 Force 的標準名稱、形式、關鍵句型與判斷訊號。
2. THINK 依 `rules/Force-規範.md` 逐一比對程式與需求，找出成立的 Force 並填好關鍵句型，合併核心相同的 Force，把 Force 分組成 Problem。
3. DELEGATE 以 uv run 對每個有 2 個以上 Force 的 Force 組各執行一次 `${CLAUDE_SKILL_DIR}/scripts/match_patterns.py --catalog ${CLAUDE_SKILL_DIR}/patterns --forces <Force 名稱[:形式]...>`，取得每個相關模式的門檻判定（命中、缺少、是否達門檻）與達門檻模式的整張模式卡。
4. THINK 對達門檻的模式比對模式卡的 Context 與判斷訊號，判定要套的模式；未達門檻、Context 不符，或必須改變契約、資料表或可觀察行為才套得上者，記為「未套用」並保留原因。
5. WRITE 沒有任何要套的模式時，不產生任何檔案，向呼叫者回報結論「不套用」，以及每個找到或考慮過的 Force、它的 `檔:行`、成立與否與缺少什麼，然後結束。

## Phase 3 -- 畫出現況
1. THINK 依 `rules/現況建模-規範.md` 從程式拆出 class、屬性、方法、關係與 package。
2. THINK 依 `rules/Note-規範.md` 為每個 class 定出職責 note，為每個有實作的方法寫出 pseudocode note。
3. WRITE 複製 `templates/class-diagram.puml` 並參照 `templates/class-diagram.example.puml` 改寫填位符號，寫入 `<產出目錄>/01-current-class.puml`；動作為判斷時，產出目錄是新建的 `<plan 目錄>/uml/<NN>-<Problem 所在的主要 class>-<模式中文名稱>/`，`<NN>` 為 `uml/` 下既有最大編號加一的兩位數，有多個 Problem 時以第一個命名，沒有 plan 目錄時由使用者指定。
4. WRITE 複製 `templates/forces-diagram.puml` 並參照 `templates/forces-diagram.example.puml` 改寫填位符號，寫入 `<產出目錄>/02-forces.puml`。

## Phase 4 -- 設計套用後的架構
1. WRITE 套用狀態模式時，複製 `templates/state-machine.puml` 並參照 `templates/state-machine.example.puml` 改寫填位符號，依屬性值域列出狀態、事件、guard 與 entry／exit，寫入 `<產出目錄>/03-state-machine.puml`；沒有套用狀態模式則略過。
2. THINK 依 `rules/模式套用-規範.md` 與模式卡的 Form、套用規則、版本選用，把每個 Problem 改寫成套用後的類別、關係與 note；設計時才發現套不上的 Problem 移到「未套用」，沒有剩下任何 Problem 時，以已完成的圖寫出狀態為「不套用」的 design.md，依 Phase 2 第 5 步回報後結束。
3. THINK 依 `rules/模組層級-規範.md` 檢查 package 劃分、抽象的位置與 package 間的依賴方向，並標出各 package 的穩定層級。
4. THINK 以套用後的類別再依 Phase 2 第 2 至 4 步找一次 Force；出現新 Problem 則回到第 2 步，直到沒有新 Problem。
5. WRITE 複製 `templates/design-class.puml` 並參照 `templates/design-class.example.puml` 改寫填位符號，寫入 `<產出目錄>/04-design-class.puml`。

## Phase 5 -- 驗證圖檔與標示差異
1. DELEGATE 對產出目錄內 `.clean.puml` 以外的每個 .puml 執行 `plantuml -tsvg <檔案>` 與 `PLANTUML_LIMIT_SIZE=16384 plantuml -tpng <檔案>`，取得語法錯誤或 SVG、PNG 圖檔；本機沒有 plantuml 時先安裝，裝不起來則保留 .puml、在設計報告註明缺少圖檔並繼續，不因此停止。
2. DELEGATE 以 uv run 對 `01-current-class.puml` 與 `04-design-class.puml`（存在時）各執行一次 `${CLAUDE_SKILL_DIR}/scripts/note_coverage.py --puml <檔案>`，取得沒有職責 note 的 class、沒有 note 的方法，以及指向不存在的 class 或方法的 note。
3. WRITE 依第 1、2 步的結果修正 .puml 並重跑第 1、2 步，直到沒有語法錯誤、沒有指向錯誤的 note，且缺 note 的方法都是沒有實作的抽象方法。
4. DELEGATE 以 uv run 執行 `${CLAUDE_SKILL_DIR}/scripts/arch_diff.py --puml <產出目錄>/04-design-class.puml --base-file <產出目錄>/01-current-class.puml --clean-out <產出目錄>/04-design-class.clean.puml`，保留一份未標示的版本，把現況到套用後新增、修改、刪除的 class、成員與關係標回 `04-design-class.puml`，並輸出改動清單。
5. DELEGATE 對標示後的 `04-design-class.puml` 重跑第 1 步的兩個指令，取得更新後的圖檔。

## Phase 6 -- 排出重構步驟
1. THINK 依 `rules/重構步驟-規範.md`，把 Phase 5 第 4 步的改動清單拆成逐步可做、每步之後測試都全綠的重構步驟。

## Phase 7 -- 產出設計報告
1. DELEGATE 以 uv run 執行 `${CLAUDE_SKILL_DIR}/scripts/class_table.py --puml <產出目錄>/04-design-class.clean.puml`，取得每個 class 的角色、職責 note 與每個方法的 pseudocode，輸出 Markdown 表格。
2. WRITE 複製 `templates/design-report.md` 並參照 `templates/design-report.example.md` 改寫填位符號，嵌入各 SVG、推導表、未套用清單、模組層級、改動清單、重構步驟與第 1 步的表格，狀態寫「規劃中」，寫入 `<產出目錄>/design.md`。
3. WRITE 向呼叫者回報結論「套用」、設計目錄、每個 Problem 與要套的模式、還沒做的重構步驟、未套用的 Force 與原因、自行裁決的事項；使用者直接呼叫時請使用者審閱 design.md，並說明程式碼由 /bdd refactor 依重構步驟修改。

## Phase 8 -- 核對設計與程式
1. DELEGATE 有 Problem 已套用時，以 uv run 執行 `${CLAUDE_SKILL_DIR}/scripts/code_match.py --puml <設計目錄>/04-design-class.clean.puml --src <實際新增或修改的產品檔與圖上其他 class 的檔案>...`，取得圖上有而程式沒有的 class 與方法，以及程式有而圖上沒有的 class；全部撤回時略過。
2. THINK 逐項對照程式判定差異：模式的角色或委派還沒寫進程式，或原本的分支仍留在 Context 時，列為未完成的重構步驟，回報給呼叫者補做後重新核對並停止；其餘差異一律以測試全綠的程式為準，改圖不改程式。
3. WRITE 依第 2 步的判定修正 `04-design-class.puml`，並把已撤回的 Problem 從圖上拿掉、恢復成現況的寫法，再重跑 Phase 5 與 Phase 7 第 1 步；沒有差異也沒有部分撤回時略過，全部撤回時 04 保留原設計供查閱。
4. WRITE 更新 design.md：狀態改為「已套用」、「部分套用」或「已撤回」，寫上每個重構步驟的結果、撤回的原因，以及第 3 步更新的圖、改動清單與表格；向呼叫者回報狀態與 design.md 路徑。
