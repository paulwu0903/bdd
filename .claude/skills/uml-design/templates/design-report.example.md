# RPG 戰鬥系統 架構設計

> 需求來源：specs/plans/001-rpg-battle/spec.md
> 產出目錄：specs/plans/001-rpg-battle/uml/　比對基準：無（首次設計）

## 1. 需求與假設

兩軍角色輪流行動直到一軍全滅；角色可使用普通攻擊、水球（耗 50 MP，扣 120 hp）、火球（耗 50 MP，對每名敵人扣 50 hp），「未來會加入更多技能」；角色可能處於正常、石化（無法行動）、中毒（每回合扣 30 hp）、鼓舞（普通攻擊額外 50 hp 傷害）狀態，非正常狀態持續 3 回合後回到正常。英雄由玩家輸入索引選擇行動，AI 以 seed 選擇。

| 假設 | 依據 |
|---|---|
| 只有正常狀態可以進入石化、中毒、鼓舞，非正常狀態之間不直接切換 | 需求只說明非正常狀態結束後回到正常，沒有說明非正常狀態之間能否切換 |
| 狀態由外部（技能或事件）以 enterState 切換 | 需求沒有說明角色如何進入非正常狀態 |

## 2. 直觀設計

![01 直觀類別圖](01-intuitive-class.svg)

Role 承擔所有戰鬥行為；技能種類以 if-else 留在 `Role.executeAction`，狀態以 `state.type` 的 if-else 留在 `Role.settleEffect` 與 `Role.executeAction`；英雄與 AI 是需求本身的分類，以繼承表達。

## 3. Force 與 Problem

![02 Force 與 Problem](02-forces.svg)

| Force | 名稱（形式） | 位置 | 填好的句型或具體原因 | 依據 | 輪次 |
|---|---|---|---|---|---|
| F1 | 行為變動性（原始型） | Role.executeAction | 在 Role.executeAction 中可抽換多種行為之一，好比 BasicAttack, WaterBall, Fireball …，且未來會持續擴充。 | note 的技能 if-else；需求「未來會加入更多技能」 | 第 1 輪 |
| F2 | 擴充性 | Role.executeAction | 新增技能時希望不必修改 Role.executeAction。 | 需求「未來會加入更多技能」 | 第 1 輪 |
| F3 | 維護性 | Role.executeAction | 三種技能的扣 MP 與扣血細節寫在同一個方法裡。 | Role.executeAction 的 note | 第 1 輪 |
| F4 | 行為變動性（狀態型） | Role.settleEffect、Role.executeAction | 在 Role 中，當 state.type 在不同的狀態下，會引起多道行為上的變化，好比在 Petrochemical 和 Poisoned 下 settleEffect 的行為不同，以及在 Cheerup 和 Normal 下 executeAction(BasicAttack) 的行為也不同。 | 兩個方法 note 中判斷 state.type 的分支 | 第 1 輪 |
| F5 | 維護性 | Role.settleEffect | settleEffect 與 executeAction 都充斥著判斷 state.type 的條件式。 | 兩個方法 note | 第 1 輪 |
| F6 | 行為變動性（原始型） | Hero.selectAction、AI.selectAction | 在 selectAction 中可抽換多種行為之一，好比玩家輸入索引、電腦依 seed 選擇。 | Hero、AI 的 selectAction note | 第 1 輪 |

| Problem | 組成 Force | 門檻判定 | 套用模式 | 版本與理由 |
|---|---|---|---|---|
| P1 | F1、F2、F3 | 策略：命中 3，門檻 ≥ 2，達門檻 | 策略模式（Strategy） | 無；技能清單以建構子注入 Role |
| P2 | F4、F5 | 狀態：命中 2（缺 F3 狀態可切換性），門檻 ≥ 2，達門檻 | 狀態模式（State） | 無；初始狀態由建構子設定，切換以 enterState 方法注入 |

第 2 輪：以套用後的 Role、Skill、State 重找 Force，沒有新的 Problem。

## 4. 未套用

| 位置 | Force | 原因 |
|---|---|---|
| Hero.selectAction、AI.selectAction | F6 行為變動性（原始型） | 只有 1 個 Force：需求沒有提到會增加新的操作方式，擴充性與維護性都不成立；維持需求本身的繼承分類 |

## 5. 狀態機

![03 狀態機](03-state-machine.svg)

狀態以 `type` 與 `round` 的值域定義：正常為 `type == Normal`，其餘為該 type 且 `round ∈ 1..3`。事件 settleEffect、executeAction 對應 State 的 settle、executeAction；entry 對應 State.enterState；`[round == 0]` 的轉移寫在 State.settle 的 note。

## 6. 最終設計

![04 最終類別圖](04-design-class.svg)

| 模式 | Form 角色 | 本設計的 class |
|---|---|---|
| 策略模式 | Context | Role |
| 策略模式 | Strategy | Skill |
| 策略模式 | ConcreteStrategy | BasicAttack、WaterBall、Fireball |
| 狀態模式 | Context | Role |
| 狀態模式 | State | State |
| 狀態模式 | ConcreteState | Normal、Petrochemical、Poisoned、Cheerup |

## 7. 模組層級

| Level | package | 改變的原因 | 依賴 |
|---|---|---|---|
| 1 | character | 核心戰鬥規則與狀態 | — |
| 2 | skill | 支援的技能越來越多 | character |
| 3 | battle | 遊戲流程與組裝 | character、skill |

- 抽象位置：Skill 與 State 都放在使用它們的 Role 所在的 character；State 與各狀態同在 character，因為狀態轉移要呼叫 Role.enterState。
- 循環依賴：無，依賴只由 Level 大的 package 指向 Level 小的 package。
- 控制權：Role.executeAction 與 Role.settleEffect 的 note 寫出 `state.executeAction(this, skill, targets)`、`state.settle(this)`，回合流程由核心掌握。

## 8. 本次異動

| 異動 | 種類 | 項目 | 原因 |
|---|---|---|---|
| 新增 | class | 全部 14 個 class | 首次設計，沒有現行架構可比對，01 與 04 不標示異動 |

## 9. 契約缺口

| operationId | 缺少的內容 | 需求依據 |
|---|---|---|
| 無契約 | 無 | 需求來源為對話中的需求描述，沒有契約可比對 |

## 10. 需保存的狀態

| 狀態 | 型別與值域 | 需求依據 |
|---|---|---|
| Role.hp | int | 角色血量跨回合累計扣減，hp ≤ 0 即死亡 |
| Role.mp | int | 施放技能扣 MP，下一回合能否施放取決於剩餘 MP |
| Role.state | State：Normal／Petrochemical／Poisoned／Cheerup | 狀態決定下一回合的行動與傷害 |
| State.round | int，0..3 | 非正常狀態持續 3 回合 |
| AI.seed | int | 每次選擇後 seed 加一，下一次選擇依賴它 |

## 11. 各 class 職責與方法行為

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

## 12. 組裝方式

```
hero = new Hero(500, 200, 100, [new BasicAttack(), new WaterBall(), new Fireball()])
ai = new AI(300, 100, 80, [new BasicAttack(), new Fireball()])
new RPG([hero], [ai]).start()
```

Main 建立所有具體技能並以建構子注入 Hero、AI；Role 的建構子把初始狀態設為 Normal；之後的狀態切換由 State.settle 與外部呼叫 Role.enterState 完成。
