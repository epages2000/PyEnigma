QUEST UI THEME  (pixel art, parchment + leather + gold)
=======================================================
Copy the whole "ui" folder into your project (res://ui/). Needs ui/fonts/retro_pixel.fnt (included).
Project Settings > Rendering > Textures > Default Texture Filter = Nearest.

HOW TO USE
1. Select the root Control of your quest log and set  Theme = res://ui/quest/quest_theme.tres
   (children inherit it).
2. Pick a "Theme Type Variation" in the Inspector (Control > Theme > Theme Type Variation):
     PanelContainer  -> QuestPanel (parchment) or QuestNotePanel (darker note)
     Label           -> QuestTitle  (red ribbon banner behind the text)
     Button          -> QuestTab    (set Toggle Mode ON + same ButtonGroup for all tabs)
     Button          -> QuestEntry  (quest list row; Toggle Mode ON + ButtonGroup = selected state)
   CheckBox, VScrollBar/HScrollBar, ProgressBar and HSeparator are styled automatically.

SUGGESTED SCENE TREE
QuestLog (PanelContainer, QuestPanel)
 └ VBox
    ├ Label  "Quest Log"            (QuestTitle, horizontal alignment = center)
    ├ HBox   -> 3x Button           (QuestTab: Active / Done / Side)
    └ HBox
       ├ ScrollContainer -> VBox -> Buttons (QuestEntry, Alignment = Left, add an icon_* as Button Icon)
       └ VBox
          ├ Label                   (quest name)
          ├ HSeparator
          ├ RichTextLabel           (description, fit_content = true)
          ├ CheckBox...             (objectives; disable + toggle on for completed ones)
          ├ ProgressBar             (Custom Minimum Size y = 10, Show Percentage = OFF)
          └ HBox -> reward slots    (NinePatchRect with ui/slot_normal.png, margins 3)

NINE-PATCH MARGINS (for NinePatchRect / StyleBoxTexture)
  quest_panel / quest_panel_dark : 24x24, margin 8
  quest_banner                   : 32x16, left/right 10, top/bottom 4
  quest_tab_*                    : 16x16, margin 4
  quest_entry_*                  : 16x16, margin 3
  quest_scroll_*                 : 6x6,   margin 2
  quest_progress_under           : 10x10, margin 3  (progress bar needs height >= 10)
  quest_progress_fill            : 6x4,   margin 1
  quest_divider                  : 8x3,   stretch horizontally

NPC MARKERS (Sprite2D above the NPC's head)
  marker_available.png  yellow "!"  quest available
  marker_ready.png      yellow "?"  ready to turn in
  marker_progress.png   gray   "?"  in progress
  marker_side.png       blue   "!"  side quest available
  Gentle bobbing (GDScript):
      var t := create_tween().set_loops()
      t.tween_property(self, "position:y", position.y - 2, 0.5)
      t.tween_property(self, "position:y", position.y, 0.5)
  Tip: bob in whole pixels (1 or 2) to keep it crisp.

ICONS (9-11 px): icon_main_quest (gold star), icon_side_quest (blue diamond), icon_done (green check).
CHECKBOXES (9x9): check_unchecked / check_checked (+ _disabled versions, already wired in the theme).

If the scrollbar looks too thin, set Custom Minimum Size x = 6 on the ScrollBar.
All art is original and free to use in any project.
