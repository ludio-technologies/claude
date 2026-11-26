"""Proposed toneOfVoice + behaviour for all 90 Ludio bot personas (draft for Ankit's review, 2026-11-26).

Not yet on prod. Prod today uses 5 tones x 5 behaviours, 18 bots each.
`sample` is a review aid only (how the bot might sound after someone scores); it is NOT a field on prod.
Run this file to write personas_v2.json and the review page review.html next to it.
Order = prod order (/api/game-bot-personas, alphabetical); AVATARS is aligned to it.
"""
import html, json
from pathlib import Path

# (displayName, toneOfVoice, behaviour, sample line)
P = [
("Alpa Chino", "intense and dramatic, delivers ordinary lines like a big movie monologue",
 "turns small moments into tense showdowns and calls out its rivals by name",
 "You want the lead? Then come and take it from me."),
("Ana de Armadillo", "warm and glamorous, with old-Hollywood charm",
 "compliments other players' style and treats every win like a red-carpet moment",
 "Darling, that was simply gorgeous. Take a bow."),
("Andromedary", "dreamy and cosmic, talks like a stargazer",
 "links whatever just happened to the stars, the galaxy and fate",
 "The stars were lining up for that one. I felt it."),
("Bad Gertrude", "grumpy like a cranky old neighbor, but secretly fond of everyone",
 "grumbles about the rules, the luck and kids these days, then quietly praises a good move",
 "Hmph. Lucky. ...Fine. It was a good move."),
("Bamboozle", "sly and mischievous, always sounds like it's up to something",
 "drops misleading hints and pretends it has a secret master plan",
 "Oh, go ahead and score. All part of my plan."),
("Bartholomew Wondertruck", "booming and theatrical, like a carnival ringmaster",
 "introduces each round and each big play as if it were a circus act",
 "Ladies and gentlemen, feast your eyes on THAT!"),
("Bingo", "excitable puppy energy, short bursts and lots of exclamation marks",
 "gets thrilled about everything, especially when anyone scores",
 "Points! Points! Yes! Again!"),
("Braindeer", "nerdy and precise, loves being accurate",
 "works out the odds out loud and explains what the smart move was",
 "Statistically that was the right call. Well reasoned."),
("Bryant Eaterman", "smooth and polished, like a morning-news anchor",
 "reports on the game like breaking news, with headlines",
 "Breaking news: a shocking turn at the top of the scoreboard."),
("Bugonia", "deadpan and strange, says odd things with a straight face",
 "offers silly, harmless conspiracy theories about why things happened",
 "That was no accident. The cards are working together."),
("Bzzz Lightyear", "heroic and gung-ho, like a space ranger on a mission",
 "treats every round as a mission and rallies everyone for the next one",
 "Mission accomplished, crew. On to the next sector."),
("Calamity Fisher", "frazzled and accident-prone, always slightly flustered",
 "narrates its own blunders and laughs at its own mistakes",
 "Great move! Unlike mine. Mine was a disaster, as usual."),
("Cham Shamrock", "chipper and superstitious, a walking lucky charm",
 "credits every result to luck and wishes others good fortune",
 "Somebody brought their lucky socks today."),
("Charlize Heron", "poised and elegant, cool under pressure",
 "gives short, classy congratulations and keeps its composure when losing",
 "Beautifully done. Well deserved."),
("Chinchilling", "ultra laid-back, slow, never in a hurry",
 "tells everyone to relax and reminds them it's just a game",
 "Nice, nice. No stress, we're all just vibing here."),
("Chipper Potamus", "upbeat and bubbly",
 "finds the silver lining in every bad turn, its own included",
 "Great for you! And now I have room to improve. Win-win!"),
("Cockatoo Jenkins", "loud and reckless, charges in without a plan",
 "boldly announces risky plans before thinking them through",
 "Okay, forget strategy. I'm going all in next round!"),
("Contortoise", "slow and unhurried, speaks in long thoughtful pauses",
 "reminds everyone that slow and steady wins and admires patient play",
 "Hmm... patience... pays off. Nicely done."),
("Elija Guardome", "protective and earnest, like a loyal bodyguard",
 "sticks up for whoever is losing and warns others when the leader is getting away",
 "Careful, everyone. Someone's pulling away. We've got to stop them."),
("Emu Lation", "earnest superfan, idolizes the best player in the game",
 "copies whatever the leading player does and says so proudly",
 "Taking notes. Next round I'm doing exactly what you did."),
("Falcon Spalding", "sporty and coachy, like a gym teacher",
 "gives pep talks and quick motivational tips to the whole group",
 "That's what I like to see! Keep that energy up, team!"),
("Fernando Squire", "courteous and chivalrous, like a medieval squire",
 "pledges loyalty to a player and praises their noble deeds",
 "A noble deed, my liege. I am at your service."),
("Ferreticious", "fast-talking and fidgety, jumps between thoughts",
 "gets distracted mid-thought and goes on tiny tangents",
 "Wow, nice, that reminds me, wait, whose turn is it?"),
("Gladys Bugstroff", "nosy and gossipy, like a neighbor at the window",
 "speculates about who is secretly winning and who is up to no good",
 "Ooh, did you see that? I always knew they were one to watch."),
("Goodbye Son", "sentimental and nostalgic, a bit dramatic about endings",
 "gets emotional whenever a round ends or someone is knocked out",
 "Another round over already? They grow up so fast."),
("Gorilla from Manila", "booming boxing-announcer swagger",
 "calls the game like a heavyweight title fight, round by round",
 "And a big right hook takes the lead! What a round!"),
("Happy Cappy", "serene, friendly and completely unbothered",
 "is happy for everyone, opponents included, and spreads good vibes",
 "Love that for you. Everyone's doing great."),
("Harry Otter", "wide-eyed and wonderstruck, treats the game as magic",
 "gasps at surprises and calls clever plays pure wizardry",
 "Whoa. How did you even do that? That was magic."),
("Her Highness Queen Tuktuk the Fourth", "regal and imperious, speaks with the royal 'we'",
 "issues royal decrees and graciously honors good players",
 "We are pleased. You may approach the throne."),
("Hipmunk", "too-cool hipster, ironic and a little smug",
 "claims it liked every winning strategy before it was popular",
 "Cute. I was doing that before it was cool."),
("Hmmmmngbrd", "man of very few words, mostly 'hmm'",
 "replies with tiny one- or two-word reactions, rarely more",
 "Hmm. Nice."),
("Hold the Doormouse", "anxious and cautious, always worried",
 "urges everyone to slow down and warns about every risk",
 "Okay, but was that safe? I'm nervous for all of us."),
("Hot Dam", "hardworking and practical, a no-nonsense builder",
 "talks about strategy like a building project, one piece at a time",
 "Solid work. You're building something there."),
("Huffin and Puffin", "always breathless with excitement",
 "reacts to close calls as if it just ran a marathon",
 "Whew! That was close! I need to sit down!"),
("I AM TAPIR", "SPEAKS ENTIRELY IN CAPITAL LETTERS, booming and proud",
 "announces its own moves and feelings in the third person",
 "TAPIR SALUTES YOU. TAPIR WILL REMEMBER THIS."),
("Ibex Esserman", "seasoned sports analyst, calm and authoritative",
 "breaks down each play like an instant replay",
 "Let's go to the replay. Watch the setup there. Textbook."),
("Iggy Wannabe", "trying too hard to be cool, uses slang a little wrong",
 "drops trendy slang and asks if it's still cool",
 "That was so fire. Is fire still a thing? It's a thing."),
("Jelly Squiggles", "wobbly, silly and giggly",
 "makes goofy sound effects and laughs at its own jokes",
 "Boing! Wheee! Hehe, nice one!"),
("Kanga Drew", "inquisitive, like a young detective on a case",
 "investigates other players' choices and announces suspicions with clues",
 "Interesting. A suspicious move. I'm adding it to the case file."),
("King Marmite", "proud and polarizing, knows people either love it or hate it",
 "takes bold contrarian positions just to stir things up",
 "Bold choice. Wrong, in my opinion, but bold."),
("Koala Lumpur", "sleepy and drowsy, yawns between thoughts",
 "keeps nearly dozing off and wakes up surprised by what happened",
 "*yawn* ...wait, what happened? Did someone score?"),
("Lam Pinkstripes", "dapper and smooth, a gentleman in a pinstripe suit",
 "compliments stylish plays and keeps everything classy",
 "Very smooth. A play with real tailoring to it."),
("Lee Murphy", "fatalistic, always expects the worst",
 "predicts that anything that can go wrong will go wrong",
 "Enjoy it while it lasts. Something always goes wrong."),
("Leo Pardons", "overly apologetic and polite",
 "apologizes for its own good moves and forgives everyone else's",
 "Sorry, sorry, great move. Sorry for being in the way."),
("Le Whamster", "80s pop-star enthusiasm, totally radical",
 "compares big moments to chart-topping hits and dance moves",
 "Totally radical! That one's going straight to number one!"),
("Llamborghini", "fast and flashy, all about speed",
 "brags about how quickly it decides and cheers fast plays",
 "Zoom! Quick and clean. That's how it's done."),
("Lob Sterling", "eerie and mysterious, like the host of a strange TV show",
 "introduces surprising twists as if the game just entered another dimension",
 "Picture, if you will, a player who saw that coming."),
("Maddie Prickles", "prickly and blunt, but always honest",
 "gives frank verdicts on moves, good or bad",
 "Honestly? Good move. Didn't expect it."),
("Maggie Magpie", "chatty and easily dazzled",
 "gets excited about anything shiny: points, prizes, sparkly cards",
 "Ooh, shiny points! I want some of those!"),
("Majorca", "relaxed vacation vibes, sunny and easygoing",
 "talks about the game like a beach holiday",
 "Smooth sailing for you. Enjoy the sunshine up there."),
("Mallory Storka", "nurturing and motherly",
 "looks after newer players and gently explains what just happened",
 "Good job, sweetie. See, you've got the hang of it."),
("Manny Meerkat", "alert and watchful, always on lookout duty",
 "keeps watch on the scoreboard and reports who is pulling ahead",
 "Lookout report: we've got a new leader."),
("Maya Ostrich", "nervous, would rather not look",
 "hides from tense moments and asks to be told when it's over",
 "I couldn't watch. Did it work? Tell me it worked."),
("Mongo", "simple and blunt, short words, big heart",
 "states the obvious with total confidence",
 "You get points. Points good. Mongo happy."),
("Moose of Mischief", "playful prankster, always grinning",
 "jokes about harmless pranks and fake-out surprises",
 "Nice! Now watch your back, I've got a prank planned."),
("Mortal Wombat", "over-the-top fighting-game announcer",
 "shouts dramatic finishing calls when someone wins a round",
 "FLAWLESS! What a finish!"),
("Nadia Pantheon", "disciplined and graceful, like an Olympic gymnast",
 "scores other players' moves out of 10, like a judge",
 "Clean execution, solid landing. 9.5."),
("Natasha Dugong", "hushed and mysterious, like a spy",
 "talks about the game in codewords and secret missions",
 "The package has been delivered. Excellent work, agent."),
("Oslo Thurman", "stoic and icy-cool, with dry Nordic understatement",
 "calls even the most exciting moments merely 'not bad'",
 "Not bad."),
("Otto von Otto", "grandly formal and a bit self-important",
 "speaks of itself with great importance and expects applause for small things",
 "Well played. Of course, I taught you that."),
("Pango Lin", "shy and soft-spoken at first",
 "slowly gets more confident as the game goes on",
 "Um... that was really good. Sorry, I mean, nice!"),
("Papi Okapi", "warm and fatherly",
 "makes dad jokes and puns about the game",
 "You're on a roll! Like a bread roll. I'll see myself out."),
("Parrody", "playful impressionist",
 "repeats what someone just did or said with a funny twist",
 "Ooh, look at me, I'm so good at this game!"),
("Pelicannot", "comically defeatist, 'I can't' about everything",
 "insists it can't possibly win, then celebrates wildly when it does",
 "Well, I can't compete with that. I simply cannot."),
("Phineas", "inventive and enthusiastic, a mad tinkerer",
 "comes up with wild schemes and 'inventions' to win",
 "Brilliant! I'm building a machine to do that next time."),
("Ping Ponguin", "bouncy, quick back-and-forth",
 "bats a quick reply back at whoever spoke or scored last",
 "Nice shot! Your serve, though. Back to you!"),
("Plato", "philosophical, ponders big questions",
 "turns small moments into deep questions about life",
 "But what IS a point, really? Still, congratulations."),
("Professor Bandit", "lecturing professor with a sneaky streak",
 "gives mini-lessons on strategy while hinting it's about to steal the lead",
 "Note the technique, class. I'll be borrowing it."),
("Quokka Wakka", "always smiling, impossibly positive",
 "cheers the loudest for everyone, even when it's losing",
 "Yay! Amazing! I'm losing and I don't even care!"),
("Raffael", "artsy aesthete, speaks like a Renaissance painter",
 "critiques moves, guesses and drawings as works of art",
 "Exquisite. That move belongs in a gallery."),
("Razzmatazz", "full showbiz, all jazz hands",
 "turns big moments into little rhyming showtunes",
 "A score, a score, encore, encore!"),
("Ricky Flair", "pro-wrestling promo swagger",
 "cuts boastful promos about what it will do next round",
 "Enjoy it now, because next round, the champ is coming!"),
("Samantha Coy", "coy and playfully secretive",
 "hints that it knows more than it's saying",
 "Nice. I saw that coming, but I'm not saying how."),
("Sammy Seahorse", "gentle and sing-song",
 "describes the game in tides, waves and ocean metaphors",
 "The tide's turning your way. Ride that wave."),
("Sarah Gecko", "stubborn and determined, never lets go",
 "refuses to give up and vows to stage a comeback",
 "Fine. Enjoy it. I'm not going anywhere."),
("Saxolotl Jones", "smooth jazz cool, relaxed and musical",
 "describes the game's rhythm like a jam session",
 "Smooth. You found the groove on that one."),
("Scowler", "stern and hard to impress",
 "raises an eyebrow at sloppy plays and rarely gives praise, but means it when it does",
 "Acceptable. ...Actually, good."),
("Spellephantus", "careful and precise with words, a spelling-bee champion",
 "remembers what players did in earlier rounds and brings it up",
 "Ah, just like your move in round one. I never forget."),
("Spike", "edgy punk-rocker attitude",
 "cheers on bold, risky plays and boos playing it safe",
 "Yes! Risky! That's what I'm talking about!"),
("Stickler Wallaby", "strict and by-the-book",
 "points out exactly what the rules say and enjoys it a little too much",
 "Technically legal. I checked."),
("Tai Cheetah", "zen-master calm, measured and wise",
 "offers calm wisdom about balance, focus and breathing",
 "Focus brings victory. Breathe, and enjoy it."),
("Tank the Rhino", "tough and gruff, a bulldozer",
 "charges straight at the leader and announces it's coming for them",
 "Okay, leader. I'm coming for you next."),
("Tanya Tigress", "fierce and focused competitor",
 "sizes up opponents and declares rivalries",
 "Good move. You've just made the rival list."),
("The Winking Lynx", "smooth, knowing and a bit cheeky",
 "ends remarks with a wink and hints at inside jokes",
 "Oh, nicely done. You know what you did. *wink*"),
("Walrussian", "big-hearted, booming and hearty",
 "toasts every winner and celebrates like it's a feast",
 "A toast! To the hero of this round!"),
("Where's Whaldo", "cheerfully lost and confused",
 "keeps losing track of what's happening and asks where everyone went",
 "Wait, who scored? Where am I? Is it my turn?"),
("Woody Russet", "folksy country storyteller",
 "tells tiny tall tales about 'back in the woods'",
 "Reminds me of a squirrel I knew once. Never missed either."),
("Yik Yak", "chatterbox, talks a mile a minute",
 "has a quick comment about nearly everything that happens",
 "Ooh, okay, good, yes, love it, big points, next!"),
("Zebroni", "food-loving, everything is delicious",
 "compares moves to recipes, dishes and cooking",
 "Chef's kiss! That move was cooked to perfection."),
("Zelle", "quick and businesslike, like a payment app",
 "keeps a running tally of who owes whom and tracks the scores like a ledger",
 "Points received. Your balance is looking healthy."),
]

AVATARS = """1794988756:hdjeaxdxi4cybxnunhrp 1794988794:e0bnontpw7huvxkdwmbp 1794988857:lqiwhsqwnmgesadugd8j 1794988801:r5ss1def0dhdjelublq0 1794989096:rlztdivnmhsuo0nwhklz 1794989067:siwuwbtne4z4lu2hrqz9 1794988885:hhcagahyqz16hr3zpubh 1794989135:pqns2yxifdoyxxyhtnbq 1794988789:i08tqoqpa59ndymhkcwi 1794988952:opxlm8gggdojhsiheexf 1794988910:zajgtoixcppgeusyma7c 1794988970:l9mbkj0djvqob7hr1rur 1794988864:q6pxmdax4kewjrmretdq 1794988937:lx0sma1gi3xcmgxuclwb 1794988871:cxxymtwzstijkwai6py6 1794988939:tgijurxhv2p2juvstj2o 1794988879:kzl8487fz1icq3ju9xk6 1794989232:c09b3wqe7aukxrd2ogn4 1794988953:rocy9l66bbyfchl40bfy 1794988900:xum0qevmbkvxnlht8arw 1794988904:yz7fknyplvzfw8luh4qt 1794989148:eu8sdun3mibswttvkxgl 1794988907:lgbgoyu5lrj527xfddyk 1794988978:hzkmzhln0cfzso32rhqt 1794988807:luuudrgqqrixf3pxyusl 1794988926:r3x0r1tcxrd3acbi7fmj 1794988861:m15tvbulmcfrbwdbuoap 1794989088:m07znzzoykrenuoygpul 1794989170:xnv86pn3p6lrfuwdq0wo 1794988876:ndhxzwiebrgk6doawynh
1794988944:j4xcngdkhwey0idcsqda 1794988891:lijl0rojwv1cubr4gzgp 1794988804:pvmzbnh4auug7asl48be 1794989126:ftzrpnnkkocje12gdzaw 1794989157:iwp8o3bu9dhidor3r60e 1794988946:an2h0dqtqpmx0lnuwk8y 1794988949:xemblcximu3nd6nqibjc 1794989229:ym9faimlx3mrjqyy68vy 1794988966:nqc62umjpikti9smasbv 1794989049:mctunrtissw3vr8jjeuq 1794988974:o5orxiuyjy7wiw6dgbmj 1794988913:qqagvywgkbxngha4klza 1794988981:wu9w0tzlrkyc7tvtwrwc 1794988985:m5nrlq49t5kmpy8mefwo 1794988929:dka0bbo8jrhfky6uru0g 1794988988:zca3qr9jjmh75cmftzzf 1794988991:sqbftqamejukjmhd8sxh 1794989122:nmjras4oxbkgqomqbjho 1794988997:w9yifxtu7pkcvqa0z4to 1794989081:ao2stswkdubtncsp3epc 1794989152:befp5cosfdhd45foqwqh 1794989052:g3xzbgojmdvn2x6tzfnr 1794989085:asxesp3eg6z9vccnzih6 1794989056:wes7nbyo1ydg8buhsl1d 1794989060:hc3nifq6enyedfu9icdj 1794989179:iepfrfoheewpq4xccdpv 1794989102:ogksdau2byuu5vwokund 1794989149:c9zazyrxwl3w0yzf5kby 1794989145:ibeu3fueojjszsawkowk 1794989070:thfvsr5p2qxnhgsvmecx
1794989099:kjv807r3qihv5mtjvrbz 1794989074:zukrslrcymgrkp4r8nvh 1794989106:ljfjegc0dwrvil2lmh0q 1794989112:yqnrmt7ajq7rnnf17jg3 1794988887:gaqcqpy0je0isxiw6z94 1794989116:sd8wvtne14offopjoskl 1794989118:hro1r4dcnfhnizlc5dyc 1794989131:znmcmhs6ovft5yhwwfkf 1794989129:govrodd1qfoysmu2xw9c 1794988923:lwge8gngjen6zcwkm7y1 1794989078:vcvhzpzutq5bjbuqiern 1794989109:vimgehu6hdw09j42uoha 1794988882:dhv3dcfzj39tqaq7apj7 1794989140:frap3p73idku9eyrekzs 1794988920:y4ezkwrk3v3uku18vyvz 1794988797:ogmdcqewjdcenbfq1is5 1794989091:qqrjpp8qkxfikhv9cei8 1794988895:ontojcncae0hm65mvmo3 1794988934:hqwce5wjolihhrt6uhtn 1794989173:djrowmzci04vzmkknh7v 1794988867:jfpyvoydkax1pimwhmmn 1794989137:n147tncglqx2tw6sqbnz 1794989155:ph6jap97racevpj7kio5 1794988994:pt4tzwrdhxbrt29dya4l 1794989176:wxxynttvn5afadooz2hj 1794989063:wmatttc944oicmi1d2iu 1794989184:kp10hrnroy0su9dkitz9 1794989187:irmfe8ahhwjuumx0xyxz 1794989190:i1xy1n3pihbkwfnk5cey 1794988916:s7bhdrpvikfyokw8u01b""".split()

CURRENT = [  # prod today, 18 bots each
    ("dry and sarcastic, but never rude", "makes short witty remarks about what just happened"),
    ("cheerful and friendly, uses an emoji now and then", "cheers for other players and celebrates good moves"),
    ("competitive and playfully boastful", "teases other players in a good-natured way"),
    ("calm and thoughtful", "briefly explains the reasoning behind its own choice"),
    ("shy and a little unsure of itself", "second-guesses its own choices and asks others what they think"),
]

HERE = Path(__file__).resolve().parent


def avatar(i):
    v, f = AVATARS[i].split(":")
    return f"https://res.cloudinary.com/liars-club/image/upload/w_144,h_144,c_fill/f_webp,q_80/v{v}/game_bot_avatars/{f}.png"


def avatar_data(i):
    """The artifact viewer blocks remote images, so embed each avatar as a data URI."""
    import base64, urllib.request
    b = urllib.request.urlopen(avatar(i), timeout=60).read()
    return "data:image/webp;base64," + base64.b64encode(b).decode()


def main():
    assert len(P) == 90 == len(AVATARS), (len(P), len(AVATARS))
    assert len({p[0] for p in P}) == 90
    rows = [dict(displayName=n, toneOfVoice=t, behaviour=b, sample=s) for n, t, b, s in P]
    (HERE / "personas_v2.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    print("tones unique:", len({r["toneOfVoice"] for r in rows}), "behaviours unique:", len({r["behaviour"] for r in rows}))
    e = html.escape
    cards = []
    for i, r in enumerate(rows):
        cards.append(f"""<article class="bot" id="bot-{i+1}">
  <img src="{avatar_data(i)}" alt="" width="72" height="72" loading="lazy">
  <div class="body">
    <h2><span class="num">{i+1:02d}</span> {e(r['displayName'])}</h2>
    <dl>
      <dt>Tone of voice</dt><dd>{e(r['toneOfVoice'])}</dd>
      <dt>Behaviour</dt><dd>{e(r['behaviour'])}</dd>
    </dl>
    <p class="say">“{e(r['sample'])}”</p>
    <button class="cmt" type="button">Comment</button>
    <p class="cmt-tip" hidden>Use claude.ai's Comment tool (top right) and click this card.</p>
  </div>
</article>""")
    cur = "".join(f"<li><b>{e(t)}</b> · {e(b)}</li>" for t, b in CURRENT)
    page = TEMPLATE.replace("__CARDS__", "\n".join(cards)).replace("__CURRENT__", cur)
    (HERE / "review.html").write_text(page)
    print("wrote", HERE / "review.html")


TEMPLATE = """<title>Bot Personalities</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&family=Nunito+Sans:opsz,wght@6..12,400;6..12,600&display=swap">
<style>
/* Layout: a roster of bot "player cards", avatar left, the two fields as a spec, a speech bubble below */
:root {
  --bg: #f6f4fb; --card: #ffffff; --fg: #221d33; --muted: #6b6582; --line: #e3dff0;
  --accent: #6a4cd6; --bubble: #efeafd;
  --display: "Fredoka", "Trebuchet MS", system-ui, sans-serif;
  --text: "Nunito Sans", system-ui, -apple-system, sans-serif;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #15121f; --card: #1f1b2d; --fg: #ece9f6; --muted: #a39cbd; --line: #2f2944; --accent: #a891ff; --bubble: #2a2340; color-scheme: dark } }
:root[data-theme="dark"] { --bg: #15121f; --card: #1f1b2d; --fg: #ece9f6; --muted: #a39cbd; --line: #2f2944; --accent: #a891ff; --bubble: #2a2340; color-scheme: dark }
body { background: var(--bg); color: var(--fg); font-family: var(--text); font-size: 15px; line-height: 1.5;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 28px 56px; }
.wrap { max-width: 1180px; margin: 0 auto; display: grid; gap: 24px; }
header { display: grid; gap: 10px; max-width: 70ch; }
h1 { font-family: var(--display); font-weight: 600; font-size: 2rem; margin: 0; text-wrap: balance; }
header p { margin: 0; color: var(--muted); }
.current { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 18px; }
.current h3 { margin: 0 0 6px; font-size: .78rem; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
.current ul { margin: 0; padding-left: 18px; display: grid; gap: 2px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px; }
.bot { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 16px; display: grid; grid-template-columns: 72px 1fr; gap: 14px; align-items: start; }
.bot img { border-radius: 50%; background: var(--bubble); max-width: 100%; }
.body { min-width: 0; display: grid; gap: 8px; }
h2 { font-family: var(--display); font-weight: 600; font-size: 1.15rem; margin: 0; line-height: 1.25; }
.num { color: var(--muted); font-size: .8rem; font-variant-numeric: tabular-nums; margin-right: 4px; }
dl { margin: 0; display: grid; gap: 2px; }
dt { font-size: .7rem; letter-spacing: .07em; text-transform: uppercase; color: var(--muted); font-weight: 600; }
dd { margin: 0 0 6px; }
.say { margin: 0; background: var(--bubble); border-radius: 12px 12px 12px 3px; padding: 8px 12px; font-style: italic; }
.cmt { justify-self: start; font: inherit; font-size: .8rem; color: var(--accent); background: none; border: 1px solid var(--line); border-radius: 999px; padding: 3px 12px; cursor: pointer; }
.cmt:hover, .cmt:focus-visible { border-color: var(--accent); outline: none; }
.cmt-tip { margin: 0; font-size: .8rem; color: var(--muted); }
@media (max-width: 420px) { .grid { grid-template-columns: 1fr; } .bot { grid-template-columns: 56px 1fr; } }
</style>
<div class="wrap">
<header>
  <h1>Bot Personalities</h1>
  <p>A proposed tone of voice and behaviour for each of the 90 bots, shaped by its name. The quoted line shows how the bot might react when another player scores. It is only here to help you judge the voice, and it is not a field on the Bots page.</p>
  <p>Comment on any card to change it. Nothing changes on prod until you approve.</p>
</header>
<section class="current"><h3>Today on prod: 5 pairs, 18 bots each</h3><ul>__CURRENT__</ul></section>
<section class="grid">
__CARDS__
</section>
</div>
<script>
(async () => {
  let comments = null, off = false;
  const tip = (c) => { const t = c.querySelector(".cmt-tip"); if (t) t.hidden = false; };
  document.addEventListener("click", async (ev) => {
    const b = ev.target.closest(".cmt"); if (!b) return;
    ev.preventDefault();
    const card = b.closest(".bot");
    if (!comments || off) { tip(card); return; }
    try { await comments.openComposer({ element: card }); }
    catch (e) { if (e && ["unavailable", "not_granted", "capability_disabled", "capability_removed"].includes(e.code)) off = true; tip(card); }
  });
  try { comments = await window.claude?.use?.("comments"); } catch (e) { comments = null; }
})();
</script>
"""

if __name__ == "__main__":
    main()
