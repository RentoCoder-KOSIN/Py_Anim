# py_anim

pygame 向けスプライトアニメーションライブラリ。  
画像ファイルの命名規則からアニメフレームを自動ロードし、方向・アクション切り替えを管理します。

---

## インストール

```bash
pip install -e .
```

---

## クイックスタート

### シンプルな歩行アニメ（2フレーム×4方向）

```python
from py_anim import AnimSet, AnimPlayer

# pygame.init() 後に呼ぶ
anim_set = AnimSet.from_simple_dir(
    img_dir       = "img/",
    prefix        = "player",
    n_frames      = 2,
    fps           = 8,
    size          = (40, 40),
    fallback_path = "img/player.png",   # フレームがない場合のフォールバック
)

player_anim = AnimPlayer(anim_set, action="walk", direction="down")

# ゲームループ
while running:
    dt = clock.tick(60)

    # 向き更新（移動キーに合わせて）
    player_anim.direction = "right"

    # 移動中のみアニメ再生（停止時はフレーム0で止まる）
    player_anim.set_moving(is_moving)

    player_anim.update(dt)

    surf = player_anim.surface
    if surf:
        screen.blit(surf, (sx, sy))
```

#### 画像ファイルの命名規則

```
img/
  player_down1.png    ← 下向き フレーム1
  player_down2.png    ← 下向き フレーム2
  player_up1.png
  player_up2.png
  player_left1.png
  player_left2.png
  player_right1.png
  player_right2.png
  player.png          ← フォールバック（なくてもOK）
```

---

### 複数アクション（walk / idle / attack）

```python
anim_set = AnimSet.from_dir(
    img_dir    = "img/",
    prefix     = "hero",
    size       = (40, 40),
    directions = ("down", "up", "left", "right"),
    actions    = {
        "walk":   {"frames": 4, "fps": 10, "directional": True},
        "idle":   {"frames": 2, "fps": 4,  "directional": True},
        "attack": {"frames": 3, "fps": 14, "directional": True, "loop": False},
    },
    fallback_path = "img/hero.png",
)

hero_anim = AnimPlayer(anim_set, action="idle", direction="down")

# 攻撃アニメを1回だけ再生し、完了後 idle に戻る
hero_anim.play("attack", loop=False)
if hero_anim.finished:
    hero_anim.play("idle")
```

#### 複数アクション時のファイル命名規則

```
img/
  hero_walk_down1.png   ← {prefix}_{action}_{direction}{n}.png
  hero_walk_down2.png
  hero_idle_down1.png
  hero_idle_down2.png
  hero_attack_down1.png
  hero_attack_down2.png
  hero_attack_down3.png
  ...（他方向も同様）
```

---

## API リファレンス

### `AnimSet`

| メソッド | 説明 |
|---|---|
| `AnimSet.from_simple_dir(...)` | 歩行アニメのみを簡単にロード |
| `AnimSet.from_dir(...)` | 複数アクションをまとめてロード |
| `anim_set.get(action, direction, frame_index)` | Surface を直接取得 |
| `anim_set.config(action)` | `ActionConfig`（frames/fps/loop）を取得 |
| `anim_set.has_action(action)` | アクションが存在するか |

### `AnimPlayer`

| メソッド / プロパティ | 説明 |
|---|---|
| `player.update(dt_ms)` | フレームを進める（毎フレーム呼ぶ） |
| `player.surface` | 現在フレームの `pygame.Surface` |
| `player.direction = "right"` | 向きを変更 |
| `player.play(action, loop=True)` | アクションを切り替えて再生 |
| `player.set_moving(bool)` | 移動フラグ（walk/idle 自動切り替え） |
| `player.stop()` / `player.resume()` | 停止 / 再開 |
| `player.finished` | ループなしアニメ完了フラグ |

---

## ライセンス

MIT
