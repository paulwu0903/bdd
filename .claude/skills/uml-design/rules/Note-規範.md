# Rule 1 - 每個 class 附一則職責 note [MUST]
- 每個 class 都要有一則 class 層級 note，第一行寫這個 class 負責什麼，之後補充程式與需求中與它相關的約束（格式、長度、狀態規則、錯誤條件）。
- 多個 class 共用同一則說明時，可用浮動 note（`note "..." as N`）以 `..` 連到各 class。
- note 不重述 class 已列出的屬性與方法簽名。

## Good Example
- 第一行寫職責，接著補上狀態規則。

```
note top of State
  角色目前的狀態，決定每回合結算與能否行動。
  - 石化：3 回合內無法行動
  - 中毒：每回合結算時扣 30 hp
  - 鼓舞：攻擊行為額外造成 50 hp 傷害
end note
```

## Bad Example
- note 只是把屬性與方法再抄一次，讀者還是不知道 State 負責什麼。

```
note top of State
  round : int
  type : string
  countDown() : void
  setState(type : string) : void
end note
```

# Rule 2 - 每個有實作的方法附 pseudocode note [MUST]
- 每個有實作的方法都要有一則 pseudocode note，以 Rule 7 的寫法連到 `Class::method`。
- 含分支、迴圈、錯誤處理或呼叫其他物件的方法，note 內以 `<code>` 與 `</code>` 包住多行 pseudocode。
- 只有單一運算式的方法，note 內直接寫該運算式，不需 `<code>`。
- 只有沒有實作的抽象方法（interface 方法、`{abstract}` 方法）可以不附 note。

## Good Example
- 帶分支的 login 以 `<code>` 寫多行 pseudocode；只有一個運算式的 isDead 直接寫運算式。

```
note as UserController_login
  <code>
  body = req.readBodyAsObject<LoginRequest>()
  try {
    userView = service.login(body)
    return new ResponseEntity(200, userView)
  } catch (e) {
    if (e == 會員不存在) return new ResponseEntity(400, "Credentials Invalid")
    else if (e == 資料格式不對) return new ResponseEntity(400, "資料格式不對")
  }
  </code>
end note
UserController::login .. UserController_login
UserController_login -[hidden]- UserController

note as Role_isDead
  return hp <= 0
end note
Role::isDead .. Role_isDead
Role_isDead -[hidden]- Role
```

## Bad Example
- login 有分支與錯誤處理卻沒有 note，只能從方法名稱猜它做什麼；dispatch 的 note 只有一句籠統描述，沒有寫出流程。

```
class UserController {
  + login(req : HttpRequest) : ResponseEntity
}
note as Router_dispatch
  處理請求
end note
Router::dispatch .. Router_dispatch
Router_dispatch -[hidden]- Router
```

# Rule 3 - pseudocode 的值與訊息照抄程式 [MUST]
- pseudocode 中的數值、門檻、狀態碼、錯誤訊息與檢查順序，一律取自現有程式，不自行改寫；以具名常數表示的值，寫常數名稱與它的值。
- 套用後的圖沿用現況圖的值；兩張圖的值不同，代表重構改變了行為。
- 程式的值與需求原文不同時，照程式寫，並把差異列入回報，不在圖上修正。

## Good Example
- 傷害值與錯誤碼都與程式一致，常數寫出名稱與值。

```
程式：case 'Fireball': this.mp -= 50; targets.forEach((t) => (t.hp -= FIREBALL_DAMAGE)) // FIREBALL_DAMAGE = 50
      if (isDuplicateEntry(error)) throw new AppError('DUPLICATE_EMAIL')
pseudocode：
  if (action == Fireball) { mp -= 50; for (target in targets) target.hp -= FIREBALL_DAMAGE(50) }
  if (e == 郵件已存在) throw DUPLICATE_EMAIL
```

## Bad Example
- 傷害值與錯誤碼被改寫，漏了扣 MP，還補上程式沒有的冷卻回合，讀者會以為程式就是這樣。

```
程式：case 'Fireball': this.mp -= 50; targets.forEach((t) => (t.hp -= FIREBALL_DAMAGE)) // FIREBALL_DAMAGE = 50
      if (isDuplicateEntry(error)) throw new AppError('DUPLICATE_EMAIL')
pseudocode：
  if (action == Fireball) { for (target in targets) target.hp -= 60 }
  if (e == 郵件已存在) throw EMAIL_EXISTS
  cooldown = 2
```

# Rule 4 - 英文程式語法搭配繁體中文業務術語 [MUST]
- pseudocode 的控制結構、運算子與呼叫用英文程式語法（`if`、`else if`、`for`、`return`、`try`、`catch`、`.`、`==`）。
- 業務術語、條件與 class 層級說明用繁體中文。
- pseudocode 中引用的 class、屬性與方法名稱與圖中定義完全一致。

## Good Example
- 控制結構是英文程式語法，業務條件用中文，`caster`、`subHp` 與圖中名稱一致。

```
if (執行者是鼓舞狀態) attackee.subHp(caster.str + 50)
else attackee.subHp(caster.str)
```

## Bad Example
- 第一筆整段寫成散文，看不出分支結構；第二筆的 `reduceHealth` 在圖中不存在，圖中的方法叫 `subHp`。

```
如果執行者在鼓舞狀態就多扣五十點，不然就照攻擊力扣血。

if (caster.isCheerup) attackee.reduceHealth(caster.str + 50)
```

# Rule 5 - 入口 class 以 note 寫出組裝方式 [SHOULD]
- 入口 class（例如 Main）的 note 寫出物件如何建立與串接：建立哪些物件、註冊哪些元件、以什麼順序啟動。

## Good Example
- 讀 Main 的 note 就知道整個系統怎麼組起來、從哪裡啟動。

```
note as Main_main
  <code>
  app = new WebApplication(port: 8080)
  router = app.getRouter()
  container = app.getContainer()
  container.register(UserController, [UserService], new Singleton())
  container.register(UserService, [UserRepository], new Singleton())
  router.register(HttpMethod.POST, "/api/users", UserController, "register", ContentType.JSON)
  app.launch()
  </code>
end note
Main::main .. Main_main
Main_main -[hidden]- Main
```

## Bad Example
- Main 只有一句說明，看不出元件之間怎麼串接。

```
note as Main_main
  啟動程式
end note
Main::main .. Main_main
Main_main -[hidden]- Main
```

# Rule 6 - 不為個別 note 指定顏色 [MUST]
- note 的底色統一由樣板的 `skinparam noteBackgroundColor` 決定（粉紅），個別 note 不加 `#顏色`。
- 黃色保留給 Force，藍色保留給 Problem，只在 Force 圖使用，現況圖與套用後的圖不得使用。

## Good Example
- note 沒有個別指定顏色，沿用樣板設定的粉紅底色。

```
note as Role_settleEffect
  <code>
  if (state == Poisoned) hp -= 30
  </code>
end note
Role::settleEffect .. Role_settleEffect
Role_settleEffect -[hidden]- Role
```

## Bad Example
- 個別 note 用了黃色與藍色，與 Force 圖的 Force、Problem 標示衝突。

```
note as Role_settleEffect #yellow
  ...
end note
note top of Role #lightblue : 角色
```

# Rule 7 - method note 以獨立 note 連到方法，並放在所屬 package 內 [MUST]
- 方法的 pseudocode note 一律寫成獨立 note（`note as <Class>_<method>` ... `end note`），再以 `Class::method .. <Class>_<method>` 連到方法；不用 `note left|right of Class::method`，因為這種 note 不參與排版，class 一多就會互相覆蓋。
- 每則方法 note 緊接一行 `<Class>_<method> -[hidden]- Class`，讓 note 有兩條連線，PlantUML 才會把方法連線畫成細虛線，而不是粉紅色尖角；class 職責 note 維持 `note top of Class` 的尖角，讀者以線的樣式分辨 note 說明的是 class 還是方法。
- class 職責 note 與方法 note 都寫在該 class 所屬的 `package { }` 區塊內，否則 note 會被排到 package 外，連線拉長並與其他線交叉。
- 同一個 class 有同名方法（overload）時，連線語法無法指定簽名，改用多行的 `note right of A::"完整簽名"` ... `end note` 分別指向各個 overload；這是唯一允許 `note left|right of` 的情況。
- 圖中不使用 `set namespaceSeparator ::`，否則 `Class::method` 的寫法會失效。

## Good Example
- 方法 note 是獨立 note，連到方法並加一行隱藏連線，整段寫在 package 內；overload 以 `note right of` 加完整簽名區分。

```
package "battle" {
  class RPG {
    + start() : void
  }
  class A {
    + start(int timeoutms) : void
    + start(Duration timeout) : void
  }
  note as RPG_start
    ...
  end note
  RPG::start .. RPG_start
  RPG_start -[hidden]- RPG
  note right of A::"start(int timeoutms)"
    ...
  end note
  note right of A::"start(Duration timeout)"
    ...
  end note
}
```

## Bad Example
- 一般方法用 `note right of` 貼在旁邊，並排的 class 會讓 note 互相覆蓋；note 寫在 package 外，被排到圖的邊緣；沒有隱藏連線，連線變成粉紅尖角；overload 用連線只寫方法名稱，兩條線都接到第一個 `start`。

```
package "battle" {
  class RPG {
    + start() : void
  }
  class A {
    + start(int timeoutms) : void
    + start(Duration timeout) : void
  }
}
note right of RPG::start
  ...
end note
note as A_start_int
  ...
end note
A::start .. A_start_int
```
