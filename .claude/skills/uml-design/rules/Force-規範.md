# Rule 1 - 從 Force 出發，不先挑模式 [MUST]
- 找 Force 的素材只有兩樣：現有程式的 class、方法與分支，以及需求原文。逐一讀過，問「這裡有什麼力量在拉扯」，而不是問「這裡像哪個模式」。
- 模式是 Force 組成 Problem 之後的結果，由 `match_patterns.py` 依 Force 查出；在 Force 找齊之前，不得先決定模式。

## Good Example
- 先在 `Role.executeAction` 看到依技能種類分支的 if-else，需求又說「未來會加入更多技能」，於是記下 Force，再拿 Force 去查模式。

```
找到的 Force：
  行為變動性（原始型）  ← role.ts:42 的三個技能分支與需求「未來會加入更多技能」
  擴充性                ← 需求「新增技能不影響既有角色」
  維護性                ← role.ts:42–71 塞滿三種技能的細節
查模式：match_patterns.py --forces 行為變動性:原始型 擴充性 維護性
```

## Bad Example
- 先決定「技能看起來像策略模式」，再回頭替模式湊 Force。

```
這裡適合策略模式 → Force：行為變動性、擴充性、維護性
```

# Rule 2 - 以目錄標準名稱命名，標出形式並填好關鍵句型 [MUST]
- Force 名稱一律取自 `patterns/forces.md`。目錄沒有的力量，依目錄的命名方式（性質名詞＋英文）命名，記入報告的「未套用」清單並註明「目錄外」，由使用者決定是否加入目錄；它不參與模式門檻判定。
- 目錄中有形式的 Force，必須標出是哪一種形式（例如 `行為變動性（狀態型）`）；不同形式會指向不同模式。
- 關鍵句型的空格要換成程式中實際的 class、操作與例子；Force 圖上黃色 note 的內文就是填好的句型。
- 目錄中沒有句型的 Force，內文寫成「Force 名稱：在這段程式中的具體原因」。

## Good Example
- 標了形式，句型的每個空格都換成 RPG 程式中的實際名稱與例子。

```
note as F_skill #FFFF99
  <b>行為變動性（原始型）</b>
  在 Role.executeAction 中可抽換多種行為之一，好比 BasicAttack, WaterBall, Fireball，
  且未來會持續擴充。
end note
note as F_maint #FFFF99
  <b>維護性</b>：Role.executeAction 把三種技能的扣血與扣 MP 細節寫在同一個方法裡。
end note
```

## Bad Example
- 自創「技能多樣性」作為名稱，沒有標形式，內文也只是空泛的描述。

```
note as F1 #FFFF99
  技能多樣性：技能可能會變
end note
```

# Rule 3 - 每個 Force 指向程式的具體位置並有依據 [MUST]
- 每個 Force 都寫出 `檔:行` 與所屬的 class 或方法；說不出它落在程式哪一處的 Force，不成立。畫 Force 圖時，以紅色粗箭頭指向該 class 或該方法的 note。
- 句型中「未來會持續擴充」這類關於未來變化的判斷，依據只能是需求原文，或同一處已因不同 plan 的需求各加過一種行為（寫出需求編號）；沒有依據時，句型只寫到例子為止，這個 Force 記為「不計入門檻」，也不得用同樣的理由主張擴充性。這條對不指定形式的模式（例如樣板方法）同樣適用。

## Good Example
- Force 指向含 if-else 的程式位置，並寫出需求依據。

```
F_skill -[#Red,bold]-> Role_executeAction

| Force | 位置 | 依據 |
| 行為變動性（原始型） | Role.executeAction（backend/src/character/role.ts:42） | 三個技能分支；001/FR-004「未來會加入更多技能」 |
```

## Bad Example
- Force 沒有落在任何程式位置，依據是撰寫者自己猜的。

```
note as F_i18n #FFFF99
  <b>擴充性</b>：未來可能要支援多國語言
end note
```

# Rule 4 - 核心是同一件事才合併 [MUST]
- 兩個 Force 只有在核心是同一件事時才合併成一個；名稱相近或英文相同都不足以合併。
- `patterns/forces.md` 已經依這條規則合併過，例如「程式彈性」是「系統彈性」的別名。找到的力量與目錄中某個 Force 相似但核心不同時，就不是那個 Force。
- 同一個 class 上找到兩個核心相同的力量時，只記一個 Force，不重複計數來湊門檻。

## Good Example
- 樣板方法的「擴充維護成本」核心是重複程式造成的擴充負擔，與策略的「擴充性」核心不同，因此分開記。

```
樣板方法 F3：擴充維護成本（核心：被迫複製再改寫）
策略 F2：擴充性（核心：抽換或擴充時不改既有程式）
→ 兩個獨立的 Force
```

## Bad Example
- 「擴充性」與「維護性」的意思被當成一樣而重複計數，硬湊成兩個 Force。

```
Force：擴充性（新增技能要改 Role）
Force：維護性（新增技能要改 Role）
→ 算 2 個，達門檻
```

# Rule 5 - 至少 2 個 Force 才形成 Problem，1 個不套 [MUST]
- 同一處的 Force 成立 2 個以上（含 2 個）才形成 Problem，才套模式；只有 1 個 Force 不形成 Problem，不必執行 `match_patterns.py`，程式維持現狀。
- 模式卡另有必要 Force 時（例如單體必須含「創建管控」），缺了就不成立，即使總數已達 2 個。
- 沒有形成 Problem 的 Force 都列入回報（有設計報告時寫進「未套用」清單），寫出缺了什麼。
- 判斷結果是「不套用」也是合格的結果，不是待補的缺口；目標是剛剛好的設計模式。

## Good Example
- Hero 與 AI 的 selectAction 唯一的 Force 還不計入門檻，記為未套用，維持現有的繼承。

```
| 位置 | 成立的 Force | 缺少 | 結果 |
| Role.executeAction | 行為變動性（原始型）、擴充性、維護性 | — | 套用策略 |
| Hero/AI.selectAction | 行為變動性（原始型，不計入門檻：沒有會再增加的依據） | 擴充性、維護性 | 未套用 |
```

## Bad Example
- 只有 1 個 Force 也套模式，或為了讓每次重構都「有套模式」而硬找第二個 Force。

```
Hero/AI.selectAction：行為變動性（原始型）→ 套用策略，抽出 ActionSelector 介面
```

# Rule 6 - 不因方便或關鍵字而套模式 [MUST]
- 需求或程式中出現某個字（例如「指令」「狀態」「工廠」），不代表要套同名的模式；要看 Force 是否成立，以及模式卡的 Context 是否相符。
- 單體模式有全域變數的缺點，不可以「到處都拿得到」為理由套用；只是想共用設定、logger 這類物件時，以依賴注入傳遞。
- 指令模式的必要前提是觸發者與執行者分離：觸發者本身不做事，真正做事的是另一個實體（像遙控器操控電視）。

## Good Example
- 遊戲有「攻擊指令」，但沒有觸發者與執行者分離，也沒有可換綁定的需求，因此不套指令模式。

```
需求：玩家輸入指令 1 使用普通攻擊
檢查：Hero 自己選擇並執行行動，沒有獨立的 Invoker／Receiver，沒有「行為賦予」Force
結果：不套指令模式
```

## Bad Example
- 因為 Config 很多地方都要用，就把它做成單體。

```
class Config {
  - {static} instance : Config
  + {static} getInstance() : Config
}
理由：方便在任何地方取得設定
```

# Rule 7 - 需要多種變化的 Force，程式裡至少已有兩種 [MUST]
- 需要「多種」才成立的 Force（行為變動性的各形式、重複的程式碼、結構變動性、組合爆炸等），程式裡至少已經寫出兩種；只有一種時不成立，即使需求說之後會增加。
- 等第二種由後續的測試逼出來、寫進程式之後，再由那一次的重構判斷。

## Good Example
- 程式目前只有普通攻擊，記為不成立，等水球寫進程式後再判斷。

```
程式：Role.executeAction 只有 BasicAttack 一種行為
需求：001/FR-004「未來會加入更多技能」
判斷：行為變動性（原始型）不成立，程式裡只有一種行為 → 不套用
```

## Bad Example
- 只有一種技能就先抽出 Skill 介面，為還沒發生的變化付出成本，之後的技能也可能不適合這個介面。

```
程式：Role.executeAction 只有 BasicAttack 一種行為
判斷：需求說會增加技能 → 行為變動性成立 → 套用策略
```

# Rule 8 - 只對本範疇動到的程式找 Force [MUST]
- 找 Force 的對象是呼叫者傳入的產品檔中，本範疇新增或修改的 class 與方法，連同它們原有的部分一起看；原本只有 1 個 Force 的地方，加上本次的行為後可能達到 2 個。
- 只是延伸既有模式（例如多一個 ConcreteStrategy、多一個 State）不重新找 Force，直接沿用既有結構。
- 看到範圍外的程式有問題，或既有模式的 Force 已不成立（例如只剩一種實作）時，只列入回報，不設計修改。

## Good Example
- 本次新增「冰凍技能」與「治療」，前者延伸既有的 Skill 策略，後者改到 Role，只看 Role。

```
本範疇動到：skill/ice-bolt.ts（延伸 Skill 策略，不重找）
            character/role.ts 新增 heal(amount)（沒有變化點，0 個 Force，不套用）
未動到：    character/state.ts（不重找）
```

## Bad Example
- 每次重構都把整個後端重掃一遍，把先前已定案的結構重新設計。

```
本範疇動到：skill/ice-bolt.ts
動作：重新檢查 RPG、Role、Hero、AI、State 全部 class，把 Hero/AI 改成策略
```
