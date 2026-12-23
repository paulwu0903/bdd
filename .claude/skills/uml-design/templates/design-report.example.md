# Role 重構設計

> 狀態：已套用
> 範疇：`specs/truth/features/backend/戰鬥/使用技能.feature`、`specs/truth/features/backend/戰鬥/角色狀態.feature`
> 讀取的程式：`backend/src/character/role.ts`、`backend/src/character/state.ts`、`backend/src/battle/rpg.ts`、`backend/src/main.ts`
> 本文件記錄這次重構當下的結構；現在的結構以程式為準。

## 1. 結論

`Role` 把三種技能與四種狀態的判斷都寫在自己的方法裡，每加一種都要改 `Role`。技能套用策略模式、狀態套用狀態模式之後，新增技能只需加一個 `Skill` 實作，新增狀態只需加一個 `State` 子類別。

| 自行裁決的事項 | 依據 |
|---|---|
| 先套策略、再套狀態 | 策略只動 `executeAction` 的技能分支，改動範圍較小 |

## 2. 現況

![01 現況類別圖](01-current-class.svg)

技能種類以 if-else 寫在 `Role.executeAction`；狀態以 `state.type` 的 if-else 寫在 `Role.settleEffect` 與 `Role.executeAction`；英雄與 AI 已用繼承分開。

## 3. Force 與 Problem

![02 Force 與 Problem](02-forces.svg)

| Force | 名稱（形式） | 位置 | 填好的句型或具體原因 | 依據 | 輪次 |
|---|---|---|---|---|---|
| F1 | 行為變動性（原始型） | Role.executeAction（`backend/src/character/role.ts:42`） | 在 Role.executeAction 中可抽換多種行為之一，好比 BasicAttack, WaterBall, Fireball …，且未來會持續擴充。 | 三個技能分支；001/FR-004「未來會加入更多技能」 | 第 1 輪 |
| F2 | 擴充性 | Role.executeAction（`backend/src/character/role.ts:42`） | 新增技能時希望不必修改 Role.executeAction。 | 001/FR-004「未來會加入更多技能」 | 第 1 輪 |
| F3 | 維護性 | Role.executeAction（`backend/src/character/role.ts:42`） | 三種技能的扣 MP 與扣血細節寫在同一個方法裡。 | 方法內三段扣血與扣 MP 的細節 | 第 1 輪 |
| F4 | 行為變動性（狀態型） | Role.settleEffect（`backend/src/character/role.ts:75`）、Role.executeAction（`backend/src/character/role.ts:44`） | 在 Role 中，當 state.type 在不同的狀態下，會引起多道行為上的變化，好比在 Petrochemical 和 Poisoned 下 settleEffect 的行為不同，以及在 Cheerup 和 Normal 下 executeAction(BasicAttack) 的行為也不同。 | 兩個方法中判斷 state.type 的分支 | 第 1 輪 |
| F5 | 維護性 | Role.settleEffect（`backend/src/character/role.ts:75`） | settleEffect 與 executeAction 都充斥著判斷 state.type 的條件式。 | 兩個方法中的條件式 | 第 1 輪 |
| F6 | 行為變動性（原始型） | Hero.selectAction（`backend/src/character/hero.ts:12`）、AI.selectAction（`backend/src/character/ai.ts:15`） | 在 selectAction 中可抽換多種行為之一，好比玩家輸入索引、電腦依 seed 選擇。 | 兩種選擇方式 | 第 1 輪 |

| Problem | 組成 Force | 門檻判定 | 套用模式 | 版本與理由 |
|---|---|---|---|---|
| P1 | F1、F2、F3 | 策略：命中 3，門檻 ≥ 2，達門檻 | 策略模式（Strategy） | 無；技能清單以建構子注入 Role |
| P2 | F4、F5 | 狀態：命中 2（缺狀態可切換性），門檻 ≥ 2，達門檻 | 狀態模式（State） | 無；初始狀態由建構子設定，切換以 enterState 方法注入 |

第 2 輪：以套用後的 Role、Skill、State 重找 Force，沒有新的 Problem。

## 4. 未套用

| 位置 | Force | 原因 |
|---|---|---|
| Hero.selectAction、AI.selectAction | F6 行為變動性（原始型） | 不計入門檻：需求沒有提到會增加新的操作方式，擴充性與維護性也都不成立；維持現有的繼承 |

## 5. 狀態機

![03 狀態機](03-state-machine.svg)

狀態以 `type` 與 `round` 的值域定義：正常為 `type == Normal`，其餘為該 type 且 `round ∈ 1..3`。事件 settleEffect、executeAction 對應 State 的 settle、executeAction；entry 對應 State.enterState；`[round == 0]` 的轉移寫在 State.settle 的 note。

## 6. 套用後

![04 套用後類別圖](04-design-class.svg)

| 模式 | Form 角色 | 本設計的 class | 檔案 |
|---|---|---|---|
| 策略模式 | Context | Role | `backend/src/character/role.ts` |
| 策略模式 | Strategy | Skill | `backend/src/character/skill.ts` |
| 策略模式 | ConcreteStrategy | BasicAttack、WaterBall、Fireball | `backend/src/skill/basic-attack.ts`、`backend/src/skill/water-ball.ts`、`backend/src/skill/fireball.ts` |
| 狀態模式 | Context | Role | `backend/src/character/role.ts` |
| 狀態模式 | State | State | `backend/src/character/state.ts` |
| 狀態模式 | ConcreteState | Normal、Petrochemical、Poisoned、Cheerup | `backend/src/character/states.ts` |

## 7. 模組層級

| Level | package | 改變的原因 | 依賴 |
|---|---|---|---|
| 1 | character | 核心戰鬥規則與狀態 | — |
| 2 | skill | 支援的技能越來越多 | character |
| 3 | battle | 遊戲流程與組裝 | character、skill |

- 抽象位置：Skill 與 State 都放在使用它們的 Role 所在的 character；State 與各狀態同在 character，因為狀態轉移要呼叫 Role.enterState。
- 循環依賴：無，依賴只由 Level 大的 package 指向 Level 小的 package。
- 控制權：`Role.executeAction` 呼叫 `state.executeAction(this, skill, targets)`、`Role.settleEffect` 呼叫 `state.settle(this)`，回合流程由核心掌握。

## 8. 改動清單

| 異動 | 種類 | 項目 | 原因 |
|---|---|---|---|
| 新增 | class | Skill、BasicAttack、WaterBall、Fireball | P1 策略模式 |
| 新增 | class | Normal、Petrochemical、Poisoned、Cheerup | P2 狀態模式 |
| 刪除 | class | StateType | P2：狀態種類由各 State 子類別表示 |
| 修改 | 成員 | Role：`- skills : Skill[]`、建構子參數 `skills : Skill[]`、`+ executeAction(skill : Skill, targets : Role[]) : void` | P1 |
| 新增 | 成員 | Role：`- state : State`、`+ enterState(state : State) : void`、`+ attackPower() : int` | P2 |
| 修改 | 方法內容 | Main.main、Role.settleEffect | P1：建立技能物件並注入；P2：改為委派給 state |
| 修改 | 成員 | State：`round` 改為 `#`；新增 `enterState`、`settle`、`executeAction`、`attackPower`；刪除 `type`、`countDown` | P2 |
| 修改 | 成員 | Hero、AI：`+ selectAction(index : int) : Skill` | P1：技能由字串改為物件 |
| 新增 | 關係 | Role o-- Skill；Skill <\|.. BasicAttack、WaterBall、Fireball | P1 |
| 新增 | 關係 | State <\|-- Normal、Petrochemical、Poisoned、Cheerup | P2 |
| 修改 | 關係 | Role *-- State → Role o-- State | P2：狀態由外部以 enterState 給入 |

## 9. 重構步驟

| # | Problem | 檔案 | 做什麼 | 結果 |
|---|---|---|---|---|
| 1 | P1 | `backend/src/skill/basic-attack.ts`、`backend/src/character/role.ts` | 封裝：普通攻擊分支的內容搬到 BasicAttack.perform，原分支改成呼叫它 | 已套用 |
| 2 | P1 | `backend/src/skill/water-ball.ts`、`backend/src/character/role.ts` | 封裝：水球同上 | 已套用 |
| 3 | P1 | `backend/src/skill/fireball.ts`、`backend/src/character/role.ts` | 封裝：火球同上 | 已套用 |
| 4 | P1 | `backend/src/character/skill.ts`、`backend/src/skill/basic-attack.ts`、`backend/src/skill/water-ball.ts`、`backend/src/skill/fireball.ts` | 萃取：定義 Skill 介面，三個實作都符合它 | 已套用 |
| 5 | P1 | `backend/src/character/role.ts`、`backend/src/character/hero.ts`、`backend/src/character/ai.ts`、`backend/src/main.ts`（範圍外：組裝處必須傳入技能物件） | 委派：Role 改收 Skill[]，selectAction 回傳 Skill，executeAction 改呼叫 skill.perform，刪除技能的 if-else | 已套用 |
| 6 | P2 | `backend/src/character/state.ts`、`backend/src/character/states.ts`、`backend/src/character/role.ts` | 封裝：正常、石化、中毒、鼓舞各自成為一個 State 子類別，Role 的狀態分支改成呼叫對應的子類別 | 已套用 |
| 7 | P2 | `backend/src/character/state.ts`、`backend/src/character/states.ts` | 萃取：四個子類別的操作聯集放進抽象的 State，共用行為成為預設實作 | 已套用 |
| 8 | P2 | `backend/src/character/role.ts`、`backend/src/character/state.ts` | 委派：Role 加上 enterState，settleEffect 與 executeAction 委派給 state，刪除 StateType 與狀態的 if-else | 已套用 |

## 10. 各 class 職責與方法行為

### 類別總覽

| Class | Package | 種類 | 角色 | 職責 |
|---|---|---|---|---|
| `Main` | battle | class | 外部、內部或未受模式影響 | 程式入口（composition root）：建立角色、技能與初始狀態並注入。 |
| `RPG` | battle | class | 外部、內部或未受模式影響 | 遊戲主流程：兩軍輪流行動，直到其中一軍全滅。 每回合依序結算狀態、選擇行動、執行行動。 |
| `Role` | character | class | Context／Client 端 | 戰鬥中的角色，持有 HP、MP、STR、技能與目前狀態。 技能的效果委派給 Skill，隨狀態變化的行為委派給 State。 |
| `Skill` | character | interface | 抽象（interface／abstract） | 一種技能的效果；新增技能只需新增實作。 |
| `State` | character | abstract class | 抽象（interface／abstract） | 角色目前的狀態；預設行為為一般狀態的行為，非正常狀態持續 3 回合。 |
| `Normal` | character | class | 具體實作 | 正常狀態：不倒數。 |
| `Petrochemical` | character | class | 具體實作 | 石化：本回合無法行動。 |
| `Poisoned` | character | class | 具體實作 | 中毒：每回合扣 30 hp。 |
| `Cheerup` | character | class | 具體實作 | 鼓舞：普通攻擊額外造成 50 hp 傷害。 |
| `Hero` | character | class | 外部、內部或未受模式影響 | 由玩家操作的角色。 行動由玩家輸入的索引決定。 |
| `AI` | character | class | 外部、內部或未受模式影響 | 由電腦操作的角色。 以 seed 決定行動，每次選擇後 seed 加一。 |
| `BasicAttack` | skill | class | 具體實作 | 普通攻擊：不耗 MP，傷害為攻擊者的攻擊力。 |
| `WaterBall` | skill | class | 具體實作 | 水球：耗 50 MP，對一名目標造成 120 hp 傷害。 |
| `Fireball` | skill | class | 具體實作 | 火球：耗 50 MP，對每名目標造成 50 hp 傷害。 |

### 各類別的方法做什麼

#### Main

> 程式入口（composition root）：建立角色、技能與初始狀態並注入。

- `+ main() : void`

  ```
  hero = new Hero(500, 200, 100, [new BasicAttack(), new WaterBall(), new Fireball()])
  ai = new AI(300, 100, 80, [new BasicAttack(), new Fireball()])
  new RPG([hero], [ai]).start()
  ```

#### RPG

> 遊戲主流程：兩軍輪流行動，直到其中一軍全滅。
> 每回合依序結算狀態、選擇行動、執行行動。

屬性：`- t1 : Role[]`、`- t2 : Role[]`

- `+ <<create>> RPG(t1 : Role[], t2 : Role[])`

  ```
  this.t1 = t1
  this.t2 = t2
  ```
- `+ start() : void`

  ```
  while (!isGameOver()) {
    for (role in t1 + t2) {
      role.settleEffect()
      if (role.isDead()) continue
      action = role.selectAction(index)
      role.executeAction(action, targets)
    }
  }
  ```

#### Role

> 戰鬥中的角色，持有 HP、MP、STR、技能與目前狀態。
> 技能的效果委派給 Skill，隨狀態變化的行為委派給 State。

屬性：`- hp : int`、`- mp : int`、`- str : int`、`- skills : Skill[]`、`- state : State`

- `+ <<create>> Role(hp : int, mp : int, str : int, skills : Skill[])`

  ```
  this.state = new Normal()
  ```
- `+ executeAction(skill : Skill, targets : Role[]) : void`

  ```
  state.executeAction(this, skill, targets)
  ```
- `+ settleEffect() : void`

  ```
  state.settle(this)
  ```
- `+ enterState(state : State) : void`

  ```
  this.state = state
  this.state.enterState()
  ```
- `+ attackPower() : int`

  ```
  return state.attackPower(this)
  ```
- `+ isDead() : boolean`

  ```
  return hp <= 0
  ```

#### Skill

> 一種技能的效果；新增技能只需新增實作。

- `+ perform(caster : Role, targets : Role[]) : void`
  （無 note）

#### State

> 角色目前的狀態；預設行為為一般狀態的行為，非正常狀態持續 3 回合。

屬性：`# round : int`

- `+ enterState() : void`

  ```
  round = 3
  ```
- `+ settle(role : Role) : void`

  ```
  round -= 1
  if (round == 0) role.enterState(new Normal())
  ```
- `+ executeAction(role : Role, skill : Skill, targets : Role[]) : void`

  ```
  skill.perform(role, targets)
  ```
- `+ attackPower(role : Role) : int`

  ```
  return role.str
  ```

#### Normal

> 正常狀態：不倒數。

- `+ enterState() : void`

  ```
  do nothing
  ```
- `+ settle(role : Role) : void`

  ```
  do nothing
  ```

#### Petrochemical

> 石化：本回合無法行動。

- `+ executeAction(role : Role, skill : Skill, targets : Role[]) : void`

  ```
  skip 本回合行動
  ```

#### Poisoned

> 中毒：每回合扣 30 hp。

- `+ settle(role : Role) : void`

  ```
  role.hp -= 30
  super.settle(role)
  ```

#### Cheerup

> 鼓舞：普通攻擊額外造成 50 hp 傷害。

- `+ attackPower(role : Role) : int`

  ```
  return role.str + 50
  ```

#### Hero

> 由玩家操作的角色。
> 行動由玩家輸入的索引決定。

- `+ selectAction(index : int) : Skill`

  ```
  if (index == 0) return BasicAttack
  else return skills[index - 1]
  ```

#### AI

> 由電腦操作的角色。
> 以 seed 決定行動，每次選擇後 seed 加一。

屬性：`- seed : int`

- `+ selectAction(index : int) : Skill`

  ```
  selected = seed % 行動數量
  seed++
  if (selected == 0) return BasicAttack
  else return skills[selected - 1]
  ```

#### BasicAttack

> 普通攻擊：不耗 MP，傷害為攻擊者的攻擊力。

- `+ perform(caster : Role, targets : Role[]) : void`

  ```
  targets[0].hp -= caster.attackPower()
  ```

#### WaterBall

> 水球：耗 50 MP，對一名目標造成 120 hp 傷害。

- `+ perform(caster : Role, targets : Role[]) : void`

  ```
  caster.mp -= 50
  targets[0].hp -= 120
  ```

#### Fireball

> 火球：耗 50 MP，對每名目標造成 50 hp 傷害。

- `+ perform(caster : Role, targets : Role[]) : void`

  ```
  caster.mp -= 50
  for (target in targets) target.hp -= 50
  ```

## 11. 組裝方式

```
hero = new Hero(500, 200, 100, [new BasicAttack(), new WaterBall(), new Fireball()])
ai = new AI(300, 100, 80, [new BasicAttack(), new Fireball()])
new RPG([hero], [ai]).start()
```

Main 建立所有具體技能並以建構子注入 Hero、AI；Role 的建構子把初始狀態設為 Normal；之後的狀態切換由 State.settle 與外部呼叫 Role.enterState 完成。
