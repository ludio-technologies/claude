# Gartic Phone — collected public rules text

Gartic Phone (Onrizon, garticphone.com) has no rulebook. The fullest public description is the game client itself. Sections 1–3 below were extracted on 2026-09-19 from the live Next.js bundle at garticphone.com (server-rendered i18n strings in `__NEXT_DATA__` and the preset/constants module in `_app-*.js`). Section 4 is the community wiki (gartic-phone.fandom.com, via api.php).

## 1. Official in-game copy (English), lobby screen — https://garticphone.com/en

Mode name and one-line description as shown in the lobby's PRESETS tab:

- **AI** — Simply write and Gartic will be in charge of the drawings
- **ANIMATION** — It's time to animate! Create new animations in a collaborative way
- **BACKGROUND** — Animations with a context! Create a fixed background for your animations
- **COMPLEMENT** — Complete the sketch! Start with basic lines and see the other players' interpretation
- **CO-OP** — Create together! Starting from a sentence, add your touch to the drawings
- **CROWD** — Faster mode with fewer turns! Try it with crowds of 15 or more players
- **EXQUISITE CORPSE** — Create surrealist characters connected by the top of the drawings
- **MISSING PIECE** — Start with an incomplete drawing. Each turn one part is added and another is lost
- **ICEBREAKER** — Play with just one sentence! Ask questions and have fun with the others' drawings
- **IMPOSTOR** — Beware! The impostor must change the album's flow discreetly
- **KNOCK-OFF** — Keep yourself focused! Try to replicate the drawings while the clock gets faster
- **MASTERPIECE** — Create a piece of art! Play in a single turn with no time limit
- **MOVIE** — Create animations using 2x more turns! The clock is frozen until everyone presses "DONE"
- **NO RUSH** — Keep it calm! The clock only ticks when the majority press DONE!
- **NORMAL** — The basis of it all! Write and draw alternately until you reach the last turn
- **SANDWICH** — Start writing and keep drawing until the end! Finally, describe the last drawing
- **SCORE** — Try your best! You score a hit every time you keep the meaning of sentences and drawings
- **SECRET** — All the actions are a mystery! Drawings and sentences are hidden during the game
- **SOLO** — Make your own animation in 5 frames! Play alone or with friends
- **SPEEDRUN** — The clock is your enemy! Try to finish all of your actions before the time's out
- **STOP MOTION** — Reuse the previous frame to create movement. The eraser is your friend!
- **STORY** — Write a narrative using only the previous sentence as a reference

Custom-settings labels (CUSTOM SETTINGS tab):

- optTime: TIME
- optTimeTxt: The “Dynamic” option triggers the clock only when the majority presses DONE!
- optTaskFlow: TASK FLOW
- optTaskFlowTxt: Choose different task flows to vary your gameplay
- optTurns: TURNS
- optTurnsTxt: Choose how many turns the players will play in order to create an album
- keep: KEEP DRAWING
- keepTxt: Continue from the previous drawings. You can even make changes
- optScore: SCOREBOARD
- optScoreTxt: Choose if you want a scoreboard at the end of the game
- optSecrecy: SECRECY
- optSecrecyTxt: Choose whether the drawings and sentences will be hidden or not
- optAnimation: ANIMATION
- optAnimationTxt: Choose to play with animation frames in the match
- optCanvasFormat: CANVAS FORMAT
- optCanvasFormatTxt: Choose the canvas aspect ratio for drawing
- moderation: MODERATION
- moderationTxt: Check the interactions before they're shown
- estimatedTime: ESTIMATED DURATION
- experimenttxt: Hey! The playability is better when there are at least 4 players. Do you really want to continue?

Option values: TIME = FAST, NORMAL, SLOW, REGRESSIVE, PROGRESSIVE, DYNAMIC, INFINITE, HOST'S DECISION, FASTER FIRST TURN, SLOWER FIRST TURN, QUICK DRAWING
TASK FLOW = WRITING, DRAWING, DRAWING, WRITING, ONLY DRAWINGS, ONLY WRITING, WRITING ONLY AT THE BEGINNING AND THE END, WRITING ONLY AT THE BEGINNING, WRITING ONLY AT THE END, SINGLE SENTENCE, SINGLE DRAWING, SOLO DRAWING, DRAWINGS WITH A BACKGROUND, DRAWINGS WITH A BACKGROUND, NO PREVIEW, WRITING, AI DRAWING
TURNS = FEW, MOST, ALL, ALL +1, 200%, 300%, SINGLE TURN, 2/3/4/5/6/7/8/9/10/15/20/30 TURNS
KEEP DRAWING = DISABLED, ALL DRAWINGS, ONLY THE PREVIOUS DRAWING, CONNECTED BY THE TOP
CANVAS FORMAT = STANDARD, SQUARE, PHOTO
Player-count options: 4, 5, 6, 7, 8, 9, 10, 12, 14 (default), 16, 18, 20, 30, 50.

## 2. Official in-game copy — turn screens and album

### Drawing / writing screens (/start, /write, /draw, /memory, /reply)

- startconversation: WRITE A SENTENCE
- startword: START WITH A WORD
- starthistory: Start writing a story...
- startwriting: Start writing a word...
- ready: Done!
- edit: Edit
- send: SEND
- drawtxt1: HEY, IT'S TIME TO DRAW!
- drawtxt2: DRAW A SCENE, SO OTHERS CAN DESCRIBE IT
- drawtxt3: CREATE THE ANIMATION'S FIRST DRAWING
- drawtxt4: CREATE A NEW STEP FOR THE ANIMATION
- drawtxt5: START DRAWING A BACKGROUND
- drawtxt6: START SKETCHING SOME BASIC LINES
- drawtxt8: DRAW THE HEAD
- drawtxt9: CONTINUE WITH THE TORSO
- drawtxt10: FINISH BY DRAWING THE LEGS
- drawtxt11: THEME:
- try: NOW IT'S YOUR TURN TO DESCRIBE THIS SCENE
- typeit: Type your description for this scene here...
- reproducedrawing: MEMORIZE THE DRAWING! YOU GONNA REPLICATE IT
- drawingcontinuation: YOU'RE GONNA CONTINUE THE ANIMATION FROM THIS DRAWING
- draw: DRAW IT
- replyTitle: CONTINUE THE STORY
- replyText: What's next?
- modTitle: VALIDATION
- modText: THE MODERATOR IS CHECKING THE LATEST INTERACTIONS
- aiTitle: HOLD THE LINE
- aiText: It's AI's turn to draw!
- crossLine: Cross this line:
- sendConfirm: SEND DRAWING
- sendConfirmTxt: Ready to send your drawing? You cannot edit it after sending.

### Album screen (/book)

- exit: HOME
- bookAuthor: ###'S ALBUM
- previous: Back
- next: Next
- newgame: New turn
- continue: Continue
- end: End of ###'s album
- players: PLAYERS
- waiting: WAITING FOR THE HOST TO PROCEED
- waitingImpostor: GENERATING THE NEXT ALBUM. PLEASE, WAIT
- modeothers: Waiting for the host to start the album's visualization
- display: SHOW
- waitingtoplay: WAITING FOR THE NEW TURN
- share: .GIF
- choose: ALBUM'S SETTINGS
- exhibition: DISPLAY MODE
- exhibitiontext: Choose how the drawings and sentences will be shown to the players
- auto: AUTO
- manual: MANUAL
- narration: VOICE-OVER
- narrationtext: Automatic voice-over of the sentences
- on: ON
- off: OFF
- orientation: EXHIBITION FLOW
- orientationtext: Choose if the albums will be shown from the beginning or from the end
- ori_start: BEGINNING
- ori_end: END
- start: START
- empty: EMPTY
- block: BLOCKED
- suspects: THE MEANING HAS CHANGED! SUSPECTS HAVE BEEN DETECTED
- animation: ANIMATION
- result: RESULT

### Ranking screen (/rank, Score mode)

- players: RANKING
- rkg: ROUND ###
- newGame: PROCEED
- finish: FINISH
- exit: HOME
- waiting: WAITING FOR THE HOST TO PROCEED

### Late-joiner screen (/waiting)

- waiting: THE GAME HAS ALREADY BEGUN
- waitingtxt: WHEN THE TURN IS OVER, YOU WILL BE REDIRECTED TO THE ALBUM'S VISUALIZATION

## 3. Decoded mode presets (from `_app-*.js` constants module)

Client default timers (ms constants used by the countdown component on each screen): first sentence = 50 000 ms (`/start`), description or story sentence = 40 000 ms (`/write`, `/reply`), drawing = 150 000 ms (`/draw`, `/memory`); QUICK DRAWING flow uses 0.2 x 150 000 = 30 000 ms. The estimated-duration function multiplies these by the TIME setting: SLOW x2, NORMAL x1, FAST x0.5, FASTER FIRST TURN = first turn x0.2, SLOWER FIRST TURN = first turn x2, REGRESSIVE / PROGRESSIVE = geometric ramp between x2 and x0.2 across the turns, DYNAMIC / INFINITE / HOST'S DECISION = no estimate (clock starts only when the majority press DONE / never / when the host says). Moderation adds 12 000 ms + 1 500 ms per turn per turn.

TURNS: FEW = round(0.50 x players), MOST = round(0.75 x players), ALL = players, ALL+1 = players+1, 200% = 2 x players, 300% = 3 x players (FEW/MOST/ALL floored at 4); fixed values 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30.

Canvas: 758 x 424 logical px (1516 x 848 backing store) for STANDARD; 848 x 848 SQUARE; 1272 x 848 PHOTO. Exquisite Corpse connector strip = 64 backing px = 32 logical px = 7.54% of canvas height.

Preset table (mode id → non-default settings; defaults are secrecy OFF, time NORMAL, turns ALL, flow WRITING→DRAWING, scoreboard OFF, animation OFF, keep drawing DISABLED):

| id | Mode | TIME | TURNS | TASK FLOW | KEEP DRAWING | other |
|---|---|---|---|---|---|---|
| 1 | NORMAL | normal | all | writing, drawing | disabled | |
| 3 | SECRET | fast | all | writing, drawing | disabled | secrecy ON |
| 5 | SANDWICH | normal | all | writing only at the beginning and the end | disabled | |
| 8 | KNOCK-OFF | regressive | all | only drawings | disabled | |
| 9 | ICEBREAKER | normal | all+1 | single sentence | disabled | |
| 10 | SCORE | normal | all | writing, drawing | disabled | scoreboard ON |
| 11 | ANIMATION | normal | all | only drawings | disabled | animation ON |
| 13 | SOLO | dynamic | 5 turns | solo drawing | disabled | animation ON |
| 14 | BACKGROUND | slower first turn | 200% | drawings with a background | disabled | animation ON |
| 15 | COMPLEMENT | faster first turn | all+1 | drawings with a background, no preview | disabled | |
| 17 | STORY | normal | all | only writing | disabled | |
| 18 | CO-OP | fast | 6 turns | single sentence | all drawings | |
| 20 | MASTERPIECE | host's decision | single turn | solo drawing | disabled | |
| 21 | MISSING PIECE | normal | all | only drawings | only the previous drawing | |
| 24 | EXQUISITE CORPSE | slow | 3 turns | only drawings | connected by the top | |

Retired / hidden presets still present in the constants (not in the current lobby list): 2 NO RUSH (dynamic), 4 (all turns, unnamed), 6 SPEEDRUN (fast), 7 CROWD (fast, few turns), 12 MOVIE (infinite, 200%, single sentence, animation), 19 STOP MOTION (only drawings, animation, keep all drawings). Strings also exist for IMPOSTOR ("Beware! The impostor must change the album's flow discreetly") and AI ("Simply write and Gartic will be in charge of the drawings", flow WRITING, AI DRAWING).

Exquisite Corpse rendering (from `/draw` and `/book` chunks): the draw screen overlays a dashed line at 7.54% from the bottom with the label "Cross this line:" on every turn except the last, and a dashed line at 7.54% from the top on every turn except the first. Stroke command type 12 = "clear everything below y = 64" — the previous drawing is replayed shifted so its bottom strip lands in the top 64 px, then everything below is wiped, so the new drawer sees only what crossed the line. The album stitches the N drawings onto one canvas of height (848 − 64) x N + 64, drawing i at y = (848 − 64) x i, so consecutive parts overlap by exactly the 64 px strip; download is .PNG (other modes .GIF).

## 4. Gartic Phone Wiki (gartic-phone.fandom.com)

### Album

<!-- source: https://gartic-phone.fandom.com/wiki/Album -->


An '''album''' is a series of sentences and images sent from a player in the form of a chat box. A sentence or a drawing would be sent in the form of a speech bubble with the [[profile]] of the player displaying beside it.

The UI of the chat/album would have the players panel on the left side and the chat/album on the right.

__TOC__
==Settings==

While playing any game mode, the player that created the lobby has 2 or 3 settings for the album in the chat box of any game mode.
These settings are:
*'''Display mode:''' The lobby starter can choose how the drawings and sentences will be shown to the player (could either be automatic or manual).
*'''Voice-over:''' The lobby starter can choose if there should be automatic voice-over of the written sentences or not.
*'''Exhibition flow:''' The lobby starter can choose if the albums will be shown from the beginning or from the end.

== List of modes with their album setting options==
This is a list of all of the modes in ''[[Gartic Phone]]'' with their existence of the album settings:
{| class="article-table"
!Name
!Display mode
!Voice-over
!Exhibition flow
|-
|[[Normal]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Knock-Off]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Secret]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Animation]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Icebreaker]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Complement]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Masterpiece]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Story]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Missing Piece]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Co-op]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Score]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Sandwich]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Crowd]]||{{yes}}||{{yes}}||{{yes}}
|-
|[[Background]]||{{yes}}||{{no}}||{{yes}}
|-
|[[Solo]]||{{yes}}||{{yes}}||{{yes}}
|}

==Gartic response==

In the modes [[Animation]] and [[Background]], an auto-response is generated by a bot named "Gartic", which has its [https://garticphone.com/images/avatar/phone.svg own avatar] of a purple telephone with a face.

In those game modes, the individual frames from a player would be posted frame by frame, while the auto-response bot would respond with the series of frames turned into a single animation once the last frame of the player's animation is posted.

The auto-response features a media player for the animation, including the speed of the animation (1's, 2's, 3's, 4's, 10's) and the looping options (from top to bottom, the icons signify: looping the animation infinitely, looping the animation forwards then backwards then repeat, playing the animation once then pause).
[[Category:Gartic Phone]]

### Animation

<!-- source: https://gartic-phone.fandom.com/wiki/Animation -->

{{Mode
|image1=Animation.png
|has_timer=Yes (standard)
|has_writing=No
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Animation''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''It's time to animate! Create new animations in a collaborative way."

== Mode info ==
*'''Has timer?''' Yes (standard)
*'''Involves writing?''' No
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as a red ball that has bounced. It had an initial point, then went to the bottom to bounce up again.
{{Modes}}

### Background

<!-- source: https://gartic-phone.fandom.com/wiki/Background -->

{{Mode
|image1=Background.svg
|has_timer=Yes (extended time limit)
|has_writing=No
|has_drawing=Yes
|previous_prompt=Yes (however, the prompt is faded)
}}
'''Background''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Animations with a context! Create a fixed background for your animations."

== Mode info ==
*'''Has timer?''' Yes (extended time limit)
*'''Involves writing?''' No
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes (however, the prompt is faded)

== Icon ==
The icon of this game mode is represented as a picture of a pair of mountains with the sun, and to its upper right corner is a translucent image of a drawing of a pair of stickmen, with the one on the left being the previous frame and the one on the right being the current frame.
{{Modes}}

### Co-op

<!-- source: https://gartic-phone.fandom.com/wiki/Co-op -->

{{Mode
|image1=Co-op.svg
|has_timer=Yes
|has_drawing=Yes
|has_writing=Yes
}}

'''Co-op''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.

== Description ==
"''Create together! Starting from a sentence, add touch to your drawings!''"

== Mode info ==
* '''Has timer?''' Yes (Slow timer)
* '''Involves writing?''' On the first part, yes
* '''Involves drawing?''' Yes
* '''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as two hands with two pencils drawing a pear on the same paper.
{{Modes}}

### Complement

<!-- source: https://gartic-phone.fandom.com/wiki/Complement -->

{{Mode
|image1=Complement.svg
|has_timer=Yes (short for the first round, standard for the rest)
|has_writing=No
|has_drawing=Yes
|previous_prompt=Yes (cannot be erased)
}}
'''Complement''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Complete the sketch! Start with basic line and see the other players' interpretation."

== Icon ==
The icon of this game mode is represented as two papers: one with an incomplete sketch of an apple with a magenta arrow above it and the other paper having a complete drawing of an apple.
{{Modes}}

### Crowd

<!-- source: https://gartic-phone.fandom.com/wiki/Crowd -->

{{Mode
|image1=Crowd.png
|has_timer=Yes (accelerated time limit)
|has_writing=Yes
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Crowd''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.

In May-June 2024, this game mode was removed and replaced by [[Exquisite Corpse]].
__TOC__
== Description ==
"''Faster mode with fewer turns! Try it with crowds of 15 or more players."

== Mode info ==
*'''Has timer?''' Yes (accelerated time limit)
*'''Involves writing?''' Yes
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as a green container with a bunch of colored pencils.
[[Category:Game modes]]
[[Category:Gartic Phone]]

### Drawing and writing

<!-- source: https://gartic-phone.fandom.com/wiki/Drawing_and_writing -->

{{tocright}}'''Drawing''' and '''writing''' are key mechanics in ''[[Gartic Phone]]''. Writing involves writing sentences for various purposes (depending on the [[game modes]]) and drawing would involve drawing images, animations, etc, using a drawing tool for it.

==Drawing tool==

The drawing tool is a tool that is used for drawing and is found in all of the game modes that support drawing (basically, all of the modes except [[Sandwich]]).

The drawing tool, from left to right, includes:
*'''18 colors:''' black, white, pine, green, gold, yellow, dark gray, silver, burgundy, red, plum, pink, blue, cyan, brown, orange, coral, and beige (there is also an option for a custom color).
*'''Brush thickness:''' Very small, small, medium, large, very large.
*'''Opacity:''' Opacity of the color of the brush.
*'''Several drawing tools:''' Pencil, eraser, rectangle borders, circle borders, filled rectangle, filled circle, line connected from dots, paint bucket, undo, redo.
In a mode like [[Animation]], instead of filled rectangle, filled circle, and paint bucket, there are eye dropper, alternative color, and displaying previous frame tools.

==Game modes with drawing==
*[[Normal]]
*[[Knock-Off]]
*[[Secret]]
*[[Animation]]
*[[Icebreaker]]
*[[Complement]]
*[[Masterpiece]]
*[[Missing Piece]]
*[[Co-op]]
*[[Score]]
*[[Crowd]]
*[[Background]]
*[[Solo]]

==Game modes with writing==
*[[Normal]]
*[[Secret]]
*[[Story]]
*[[Co-op]]
*[[Score]]
*[[Sandwich]]
*[[Crowd]]
[[Category:Gartic Phone]]

### Exquisite Corpse

<!-- source: https://gartic-phone.fandom.com/wiki/Exquisite_Corpse -->

{{Mode
|image1=Exquisite Corpse.svg
|has_timer=Yes
|has_writing=No
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Exquisite Corpse''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.

The game mode was added in May-June 2024, replacing the [[Crowd]] game mode.
__TOC__
== Description ==
"''Create surrealist characters connected by the top of the drawings."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' No
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented by a paper, folded into 3 parts, with the first part being a head with a mustache, the second being a Superman shirt, and the third being a green mermaid tail.
{{Modes}}

### Game modes

<!-- source: https://gartic-phone.fandom.com/wiki/Game_modes -->

This is a list of '''15 game modes''' in ''[[Gartic Phone]]'':

== Modes ==
{| class="wikitable sortable"
!Icon
!Mode
!Description
!Has Writing
!Has Drawing
|-
|
|[[Normal]]
|"''The basis of it all! Write and draw alternatively until you reach the last turn."
|{{Yes}}
|{{Yes}}
|-
|
|[[Knock-Off]]
|"''Keep yourself focused! Try to replicate the drawings while the clock gets faster."
|{{No}}
|{{Yes}}<ref>Original drawing only after the first turn, replicating other drawings after that.</ref>
|-
|
|[[Animation]]
|"''It's time to animate! Create new animations in a collaborative way."
|{{No}}
|{{Yes}}
|-
|
|[[Icebreaker]]
|"''Play with just one sentence! Ask questions and have fun with others' drawings."
|{{No}}
|{{Yes}}<ref>Only after the first turn.</ref>
|-
|
|[[Exquisite Corpse]]
|"''Create surrealist characters connected by the top of the drawings."
|{{No}}
|{{Yes}}<ref>Regardless of the number of players, there are always 3 drawings to do: the head, the body, and the legs.</ref>
|-
|
|[[Complement]]
|"''Complete the sketch! Start with basic line and see the other players' interpretation."
|{{No}}
|{{Yes}}
|-
|
|[[Masterpiece]]
|"''Create a piece of art! Play in a single turn with no time limit.''"
|{{No}}
|{{Yes}}
|-
|
|[[Story]]
|"''Write a narrative using only the previous sentence as a reference.''"
|{{Yes}}
|{{No}}
|-
|
|[[Missing Piece]]
|"''Start with an incomplete drawing. Each turn one part is added and another is lost.''"
|{{No}}
|{{Yes}}
|-
|
|[[Secret]]
|"''All the actions are a mystery! Drawings and sentences are hidden during the game."
|{{Yes}}
|{{Yes}}
|-
|
|[[Co-op]]
|"''Create together! Starting from a sentence, add your touch to the drawings.''"
|{{Yes}}
|{{Yes}}
|-
|
|[[Score]]
|"''Try your best! You score a hit every time you keep the meaning of sentences and drawings."
|{{Yes}}
|{{Yes}}
|-
|
|[[Sandwich]]
|"''Start writing and keep drawing until the end! Finally, describe the last drawing."
|{{Yes}}<ref>Only on the first and last turn.</ref>
|{{Yes}}
|-
|
|[[Background]]
|"''Animations with a context! Create a fixed background for your animations."
|{{No}}
|{{Yes}}
|-
|
|[[Solo]]
|"''Make your own animation in 5 frames! Play alone or with friends."
|{{No}}
|{{Yes}}
|}

== Notes ==
<references/>
[[Category:Gartic Phone]]

### Gartic Phone Wiki

<!-- source: https://gartic-phone.fandom.com/wiki/Gartic_Phone_Wiki -->

<mainpage-leftcolumn-start />
<br style="clear: both;">
<center style="font-family:rubik">'''Welcome to the...'''</center>
<center style="font-family:rubik">'''{{SITENAME}}'''</center>
<center style="font-family:rubik; color: #de4263">'''{{NUMBEROFARTICLES}} articles • {{NUMBEROFFILES}} files • {{NUMBEROFEDITS}} edits'''</center>

<!-- About the wiki Module -->

<div style="background:#0002;padding:1em;font-family:rubik;border-left:5px solid #de4263">
'''About the wiki'''<br>
This is a wiki about the online game ''[[Gartic Phone]]'' that anybody can edit. It documents the gameplay of Gartic Phone in detail, and even documents other Gartic games.
</div><br>

<!-- Navigation Module -->

<div style="background:#0002;padding:1em;font-family:rubik;border-left:5px solid #de4263">
'''Navigation'''<br>
<div style="column-count:2">
*[[Assets]]
*[[Avatars]]
*[[Game modes]]
*[[Album]]
*[[Lobby and custom settings]]
*[[Main menu]]
*[[Profile]]
*[[Supported languages]]
*[[Drawing and writing]]
*[[How to play]]
</div>
</div>

<mainpage-endcolumn />
<mainpage-rightcolumn-start />

<!-- Helpful links -->
<div align="right" style="background:#0002;padding:20px 30px;border-right:5px solid #de4263">
'''Helpful links'''<br />
*[[w:c:community:Help:Contributing|How to Contribute]]
*[[w:c:community:Help:Contents|Guides]]
*[[w:c:community:Help:Index|All Help articles]]
</div>
<mainpage-endcolumn />
[[Category:{{SITENAME}}]]

### How to play

<!-- source: https://gartic-phone.fandom.com/wiki/How_to_play -->

These are the quick instructions on '''how to play''' ''[[Gartic Phone]]'':
;1. CALLING IS BETTER
:Invite your friends to a voice call (e.g.: Discord, Zoom)
;2. TIME TO WRITE
:Each player must write a quirky sentence
;3. TIME TO DRAW
:You gonna receive a bizarre sentence to draw
;4. WHAT IS IT?
:Try to describe one of the crazy drawings
;5. SEE WHAT HAPPENED
:Watch the hilarious results of the telephone game
;6. MAKE NEW FRIENDS
:Find thousands of Gartic players on our Discord server!

In the [[Discord activity]] version of the game, the instructions are exactly the same, but with steps 1 and 6 omitted, since the game is already played within Discord.
[[Category:Gartic Phone]]

### Icebreaker

<!-- source: https://gartic-phone.fandom.com/wiki/Icebreaker -->

{{Mode
|image1=Icebreaker.png
|has_timer=Yes
|has_writing=No
|has_drawing=Yes (only after the first turn)
|previous_prompt=Yes (only the writing prompt)
}}
'''Icebreaker''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Play with just one sentence! Ask questions and have fun with others' drawings."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' Yes(Only the first prompt)
*'''Involves drawing?''' Yes (only after the first turn)
*'''Can previous prompt be seen?''' Yes (only the writing prompt)

== Icon ==
The icon of this game mode is represented as a hammer that is breaking a block of ice.
{{Modes}}

### Knock-Off

<!-- source: https://gartic-phone.fandom.com/wiki/Knock-Off -->

{{Mode
|image1=Knock-Off.png
|has_timer=Yes (time limit gets shorter each round)
|has_writing=No
|has_drawing=Yes (original drawing only after the first turn, replicating other drawings after that)
|previous_prompt=Yes (briefly)
}}
'''Knock-Off''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Keep yourself focused! Try to replicate the drawings while the clock gets faster."

== Mode info ==
*'''Has timer?''' Yes (time limit gets shorter each round)
*'''Involves writing?''' No
*'''Involves drawing?''' Yes (original drawing only after the first turn, replicating other drawings after that)
*'''Can previous prompt be seen?''' Yes (briefly)

== Icon ==
The icon of this game mode is represented as a small pencil and three papers with a strawberry on each of them.
{{Modes}}

### Lobby and custom settings

<!-- source: https://gartic-phone.fandom.com/wiki/Lobby_and_custom_settings -->

{{tocright}}
To be able to play the web version of ''[[Gartic Phone]]'', there needs to be at least one player who will play the game, and that will be the host of the lobby. That player would be responsible for setting up the lobby and inviting players. Although there is no minimum number of players required, at least four players is recommended. The host can also kick individual players out of the lobby.

On the [[Discord activity]], the lobby is integrated with the [[main menu]]. However, customization is rather limited, since only up to 16 players can play the game, the only game mode that could be played is [[Normal]], and all of the other customization settings such as the time and task flow are omitted.

== Lobby ==
In the lobby, on the left panel, the host can choose the number of players (4, 5, 6, 7, 8, 9, 10, 12, 14 [default], 16, 18, 20, 30, or 50 players). On the right panel, they can choose one of the many [[game modes]], then continue with choosing the custom settings.

Once they are done, they can click on the "Create" button to invite some players to the lobby and use them for a single invite, then click Start to start the game. They can also copy the match settings from the URL to save them as presets of the lobby for later.

== Custom settings ==
*'''Time:'''  The host could choose how the timer would be set up (fast, normal, slow, regressive, progressive, dynamic, infinite, host's decision, faster first turn, slower first turn).
*'''Task Flow:''' The host could choose different task flows to vary the gameplay (writing -> drawing, drawing -> writing, only drawings, writing only at the beginning and the end, writing only at the beginning, writing only at the end, single sentence, single drawing, solo drawing, drawing with a background, drawing with a background without preview).
*'''Turns:''' The host could choose how many turns the players will play in order to create an album (few, most, all, all+1, 200%, 300%, single turn, 2 turns, 3 turns, 5 turns, 10 turns, 20 turns).
*'''Keep drawing:''' The host could choose a few options regarding continuing from the previous drawing, all drawings, or none.
*'''Scoreboard:''' The host could choose if they want a scoreboard at the end of the game (off/on).
*'''Secrecy:''' The host could choose whether the drawings and sentences will be hidden or not (off/on).
*'''Animation:''' The host could choose to play with animation frames in the match (off/on).
*'''Moderation:''' The host could choose whether to check the interactions before being shown to the rest of the players (off/on).
[[Category:Gartic Phone]]

### Masterpiece

<!-- source: https://gartic-phone.fandom.com/wiki/Masterpiece -->

{{Mode
|image1=Masterpiece.svg
|has_timer=No
|has_writing=No
|has_drawing=Yes
}}
'''Masterpiece''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Create a piece of art! Play in a single turn with no time limit.''"

== Mode info ==
*'''Has timer?''' No
*'''Involves writing?''' No
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' No previous prompt

== Icon ==
The icon of this game mode is represented as an oversimplified version of the Mona Lisa painting.

== Trivia ==
*As of May 2023, it is the only game mode to have no timer.
*The icon of this mode is based on the Mona Lisa.
{{Modes}}

### Missing Piece

<!-- source: https://gartic-phone.fandom.com/wiki/Missing_Piece -->

{{Mode
|image1=Missing Piece.svg
|has_timer=Yes
|has_writing=No
|has_drawing=Yes
}}
'''Missing Piece''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Start with an incomplete drawing. Each turn one part is added and another is lost."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' No
*'''Involves drawing?''' Yes

== Icon ==
The icon of this game mode is represented as a pencil with a blue person whose heading is missing but outlined.

== Trivia ==
*The file asset calls its icon "gap".
{{Modes}}

### Normal

<!-- source: https://gartic-phone.fandom.com/wiki/Normal -->

{{Mode
|image1=Normal.png
|has_timer=Yes (standard)
|has_writing=Yes
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Normal''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''The basis of it all! Write and draw alternatively until you reach the last turn."

== Mode info ==
*'''Has timer?''' Yes (standard)
*'''Involves writing?''' Yes
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as a pencil and a green notepad with something written on it.

== Trivia ==
*It is the only mode that is available in the [[Discord activity]] version of the game.<!--probs outdated-->
*The name of the SVG icon asset is called "freestyle".
{{Modes}}

### Sandwich

<!-- source: https://gartic-phone.fandom.com/wiki/Sandwich -->

{{Mode
|image1=Sandwich.png
|has_timer=Yes
|has_writing=Yes (only on the first and last turn)
|has_drawing=Yes
|previous_prompt=Yes (briefly)
}}
'''Sandwich''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Start writing and keep drawing until the end! Finally, describe the last drawing."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' Yes (only on the first and last turn)
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes (briefly)

== Icon ==
The icon of this game mode is represented as a ham and cheese sandwich with two lettuces and an olive stick stacking the sandwich.
{{Modes}}

### Score

<!-- source: https://gartic-phone.fandom.com/wiki/Score -->

{{Mode
|image1=Score.png
|has_timer=Yes
|has_writing=Yes
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Score''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Try your best! You score a hit every time you keep the meaning of sentences and drawings."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' Yes
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented a golden "1st" medal with a red ribbon on it.

== Trivia ==
* The name of this mode's SVG icon asset is "competitive".
{{Modes}}

### Secret

<!-- source: https://gartic-phone.fandom.com/wiki/Secret -->

{{Mode
|image1=Secret.png
|has_timer=Yes (fast)
|has_writing=Yes
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Secret''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''All the actions are a mystery! Drawings and sentences are hidden during the game."

== Mode info ==
*'''Has timer?''' Yes (fast)
*'''Involves writing?''' Yes
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as a green pencil with a yellow paper that has a magenta question mark on it.

== Trivia ==
*The SVG icon asset name is called "mistery", which is a misspelling of the word "mystery".
{{Modes}}

### Solo

<!-- source: https://gartic-phone.fandom.com/wiki/Solo -->

{{Mode
|image1=Solo.svg
|has_timer=Yes (only starts when half the players have finished their turn)
|has_writing=No
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Solo''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Make your own animation in 5 frames! Play alone or with friends."

== Mode info ==
*'''Has timer?''' Yes (only starts when half the players have finished their turn)
*'''Involves writing?''' No
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this game mode is represented as a blue person on a yellow chair drawing something on their tablet, which has a green frame.
{{Modes}}

### Speedrun

<!-- source: https://gartic-phone.fandom.com/wiki/Speedrun -->

{{Mode
|image1=Speedrun.png
|has_timer=Yes (accelerated time limit)
|has_writing=Yes
|has_drawing=Yes
|previous_prompt=Yes
}}
'''Speedrun''' was one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''The clock is your enemy! Try to finish all of your actions before the time's out."

== Mode info ==
*'''Has timer?''' Yes (accelerated time limit)
*'''Involves writing?''' Yes
*'''Involves drawing?''' Yes
*'''Can previous prompt be seen?''' Yes

== Icon ==
The icon of this mode is represented as a red clock with a face going so fast that there is fire behind it.

== 2023 removal ==
In the 2023 update, which introduced four new modes ([[Masterpiece]], [[Story]], [[Missing Piece]], and [[Co-op]]), this mode was removed. It is likely because of the fact that in the [[lobby and custom settings|custom settings]], the "fast" time option already existed before, making this game mode somewhat redundant.
[[Category:Game modes]]
[[Category:Gartic Phone]]

### Story

<!-- source: https://gartic-phone.fandom.com/wiki/Story -->

{{Mode
|image1=Story.svg
|has_timer=Yes
|has_writing=Yes
|has_drawing=No
}}
'''Story''' is one of the many [[game modes]] that can be played in ''[[Gartic Phone]]''.
__TOC__
== Description ==
"''Write a narrative using only the previous sentence as a reference."

== Mode info ==
*'''Has timer?''' Yes
*'''Involves writing?''' Yes
*'''Involves drawing?''' No

== Icon ==
The icon of this game mode is represented as a long paper with text on it and a pink quill.

== Trivia ==
*As of 2023, it is the only mode to not feature drawing.
{{Modes}}
