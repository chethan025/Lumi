"""What people might say to Lumi, for training the brain (train_brain.py).

{a|b} means either one, and {time} and so on are filled in from SLOTS. To teach a skill new phrases, add lines here.
Never copy a line from TEST or FRESH into PHRASES: they check the brain on things it hasn't seen. TEST's results were
used to improve the phrases, so FRESH is the fair score. Once you've fixed something it shows, write a new FRESH.
"""
SLOTS = {
    "dur": """5 minutes|10 minutes|ten minutes|20 minutes|half an hour|an hour|2 hours|45 seconds|90 seconds|a minute|
        three minutes|an hour and a half|25 minutes|15 mins|a quarter of an hour""",
    "time": "7|7 am|6:30|six thirty|8 o'clock|9 pm|noon|half past 7|quarter to 8|5 in the morning|tomorrow at 9|8 tonight",
    "app": "firefox|spotify|discord|the terminal|vs code|the calculator|settings|the browser|files|my files|visual studio",
    "city": "mysuru|bangalore|london|new york|delhi|tokyo|mumbai|paris|chennai",
    "food": "pasta|rice|eggs|tea|pizza|noodles|chicken|cake|coffee|laundry",
    "topic": """mechanical keyboards|gaming laptops|black holes|the roman empire|best linux distro|cheap flights|standing desks|
        electric cars|the french revolution|house plants|quantum computers|wireless earbuds|indian history|python tutorials|
        noise cancelling headphones|octopuses|the eiffel tower|budget phones|anime|cricket""",
    "task": """call mom|take my medicine|drink water|send the report|pay the bills|water the plants|check the oven|stretch|
        buy milk|charge my phone|submit my assignment|text my friend|feed the cat|take out the trash|go to the gym""",
    "howto": """tie a tie|boil an egg|fix a flat tire|clean a keyboard|make pancakes|fold a shirt|remove a stain|whistle|
        change a light bulb|unclog a sink|iron a shirt|learn guitar|sharpen a knife|get rid of hiccups""",
    "a": "pizza|tea|the red one|staying home|a movie|cats|the blue shirt|python|burgers",
    "b": "pasta|coffee|the black one|going out|a book|dogs|the white shirt|rust|noodles",
    "pls": "please |hey |can you |could you |okay |||||",
}

PHRASES = {
    # Things Lumi can do
    "time": """what time is it|{pls}tell me the time|do you have the time|what's the clock saying|how late is it|got the time|
        what hour is it|is it late|check the clock|current time|is it past midnight yet""",
    "date": """what's the date|what day is it|what's today|which day is today|is it monday today|what month is it|
        what's the date today|is it friday yet|what day of the week is it|tell me today's date|is it the weekend yet|
        {pls}remind me what {day|date} it is|what day are we on|is tomorrow {friday|sunday|monday}|did the month change|
        what's the date of today|which date is it""",
    "weather": """how's the weather|is it going to rain {today|tonight|}|do i need an umbrella|do i need a jacket {today|}|
        how hot is it {outside|in {city}}|is it cold out|what's it like outside|will it be sunny|how's it looking outside in {city}|
        should i take a coat|is it raining in {city}|weather for {city}|is it nice out|how cold is it in {city}|is it snowing in {city}|
        how warm is it today|do i need sunscreen|is it humid in {city}|
        will i {get wet|freeze|melt} {outside|today|}|is a storm coming|
        should i {wear|bring} {a sweater|a raincoat|shorts|an umbrella}|
        is it {sunny|windy|hot|freezing|cloudy} {in {city}|outside|today}""",
    "battery": """how much {battery|charge|power|juice} {do i have|is left|have i got left}|am i {charging|plugged in}|
        do i need to plug in|is my laptop about to die|do i need to charge {my laptop|the laptop|}|{pls}check my charge|
        is the laptop charging|how charged am i|what percent am i at|when will my laptop die|is it plugged in|
        how full is the charge|are we low on power|what's my power level|
        will this laptop last {another hour|much longer|the night|until lunch}|how long until the laptop dies|
        is there enough charge for a movie|how's the laptop holding up on power|should i find my charger""",
    "screenshot": """{pls}{capture|grab|snap} {the|my|this} screen|{pls}take a {picture|photo|snapshot|snap|pic} of {the|my|this} screen|
        {pls}save what's on my screen|{pls}print screen|screen capture|get a picture of this window|{pls}grab a shot of my desktop|
        {pls}capture what i'm looking at|{pls}save an image of my screen|
        {pls}snap {what i see|what's in front of me|this window|this page}|
        i {need|want} {a picture|an image|a copy} of {this page|this window|my screen}|
        save an image of {this|this page|the window}|snapshot please|{pls}capture this {page|window|chat|video frame}|
        screen grab|keep a picture of this chat""",
    "lock": """{pls}lock {up|it|this|my pc|everything}|i'm stepping away|{pls}secure my {laptop|computer|pc}|i'm leaving my desk|
        don't let anyone use my {laptop|computer}|{pls}lock me out|someone's coming hide my screen|i'll be away from my computer|
        keep people off my laptop while i'm gone|put up the lock screen|
        i'm going {out|for coffee|to the bathroom|to a meeting} lock {it|the laptop|my screen}|brb lock it|
        lock up please|lock the {laptop|computer|pc|machine}|{pls}lock everything up|i'm heading out lock my computer""",
    "open_app": """{pls}{open|launch|start|run|fire up|bring up|pull up|load|get} {app}|{pls}{open|start} up {app}|i need {app}|
        i want to use {app}|{pls}show me {app}|{pls}switch to {app}|take me to {app}|let's go to {app}|where's {app}|boot up {app}|
        {pls}get {app} going|i want to browse the web|i need to write some code|
        {pls}put {app} on {the screen|}|{pls}pop open {app}|i feel like {using|opening} {app}|let me see {app}|
        can i have {app}|{app} please|time for {app}|jump into {app}""",
    "close_app": """{pls}{close|quit|exit|kill|shut|terminate|end|force quit|shut down} {app}|{pls}close {app} {down|for me|now}|
        {pls}{close|kill|quit} {obsidian|steam|chrome|the game|telegram|the video player|zoom|gimp|vlc}|{pls}get rid of {app}|
        i'm done with {app}|i don't need {app} {anymore|any more|open}|{app} can go|make {app} go away|{pls}get out of {app}|
        {pls}{close|kill|shut|get rid of} {this|the|that} {tab|window|app|application|program|page}|{pls}close {it|all tabs|all my tabs}|
        i'm done with this {tab|window|page|app}|i don't need this {tab|window|page|app} {anymore|}|{pls}{reopen|bring back} {the|that|my last} tab|
        {pls}{stop|end} the {app|program|process}|{app} is {frozen|stuck|not responding} kill it|{pls}stop running {app}|
        {pls}kill {the|that} process|{pls}take {app} off {my|the} screen|enough {app} for today|{pls}exit out of {app}|
        too many tabs close {one|this one}""",
    "volume_up": """{pls}turn {it|the sound|the music|this} up {a bit|a little|}|i can't hear {anything|it|you|the music|this}|louder|
        {pls}make it louder|it's too quiet|crank it up|pump it up|{pls}raise the sound|speak up|{pls}increase the sound|
        this is way too quiet|can barely hear this|blast it|more volume|a bit louder please|
        not loud enough|it isn't loud enough|this could be louder|{pls}bump {it|the volume} up|{pls}bring the sound up|
        why is it so quiet|the sound is too low|the video is so quiet|i want it louder|can't hear a thing|
        make some noise""",
    "volume_down": """{pls}turn {it|the sound|the music|this} down {a bit|a little|}|{it's|this is|that's|the music is} {too|so|way too} loud|
        quieter|{pls}make it quieter|{pls}lower the sound|my ears hurt|keep it down|not so loud|less noise please|{pls}soften the sound|
        you're too loud|tone it down|bring the sound down|i'll wake everyone up with this noise|
        not so noisy|could it be any louder turn it down|does it have to be this loud|{pls}ease up on the {noise|sound}|
        shh a bit quieter|the sound is too high|way too noisy|bring it down a bit|it doesn't need to be this loud|
        take it down a little""",
    "mute": """{pls}{kill|cut|turn off} the {sound|audio}|no sound|{pls}silence {it|everything|the laptop|my laptop}|{pls}make it silent|
        shut off the audio|sound off|i need total silence|{pls}turn the audio off|go silent|i don't want any sound|
        {pls}{shush|hush} {the computer|my computer|everything}|shush|{pls}no audio|i don't want to hear anything|
        make the laptop quiet|silence please|sound off now|stop all sound|zero sound|quiet the speakers""",
    "unmute": """{pls}{turn on|bring back|restore} the {sound|audio}|sound on|give me the sound back|{pls}turn the audio back on|
        i want to hear things again|un mute|why is there no sound turn it back on|let me hear it again|sound back on please""",
    "brightness_up": """{pls}{make|turn} the screen {brighter|up}|{my|the} screen is too {dark|dim}|i can't see {my|the} screen|
        {pls}brighten {it|the screen|my screen|the display}|more light on the screen|the display is so dim|{pls}turn up the backlight|
        it's too dark to read this screen|light up my screen more|{pls}increase the screen light|
        {pls}bump up the screen light|not bright enough|the screen isn't bright enough|the screen is nearly black|
        i need more light on this display|why is the display so dark""",
    "brightness_down": """{pls}{make|turn} the screen {darker|down}|{my|the} screen is too {bright|harsh}|my eyes hurt from this screen|
        {pls}dim {it|the screen|my screen|the display}|the screen is blinding me|less light on the screen|{pls}turn down the backlight|
        this display is burning my eyes|the screen is hurting my eyes|darken the display|{pls}reduce the screen light|
        {pls}ease the {brightness|screen}|{pls}take the screen light down|the screen is like a flashlight|
        too much light from the screen|less bright please|it's late make the screen softer|{pls}soften the display|
        go easy on my eyes dim the display""",
    "play": """{pls}{put on|start|resume} {some|the|my} {music|tunes|songs}|i want to hear some music|continue the song|keep the music going|
        {pls}unpause|carry on with the music|let's have some music|hit play|music please|get the music going again|drop the beat|
        start the song again|continue playing""",
    "pause": """{pls}{stop|halt|hold} the {music|song|track|video}|{pls}stop playing|hold the music|no more music|music off|
        {pls}turn off the music|cut the music|stop this song|hold on stop the song|kill the music|give the music a rest|freeze the video""",
    "next_track": """{pls}skip {this|it|this one}|{pls}next {one|up}|i {don't like|hate} this {song|one|track}|{pls}play something else|
        change the song|another song|not this one|this song sucks|move on to the next one|skip ahead|i'm sick of this song|
        put on a different song|
        get this off|i'm bored of this song|next please|boring song|this one's terrible skip|let's hear another one|
        switch the song|different track please""",
    "previous_track": """{pls}go back {a song|to the last song|one song|a track}|{pls}play {that|the last one|the last song} again|last song|
        i liked the one before|{pls}play the one before this|what was that last song play it again|back one track|
        rewind to the last track|the song before this one please|return to the previous one|
        {pls}play the {previous|earlier} one|i want {that|the} last song back|the song that was on before|go back one|
        put the last track back on|bring back that last song|the one that just played please""",
    "timer": """{pls}give me {dur} {for the {food}|}|{pls}{count down|countdown} {dur}|{pls}time {me for |}{dur}|{dur} for the {food}|
        {pls}let me know when {dur} {is|are} up|start a countdown {for|of} {dur}|tell me when {dur} {have|has} passed|
        ping me in {dur}|the {food} needs {dur}|{pls}set {dur} on the clock|{dur} countdown|i need {dur} for the {food}|
        start timing {dur}|buzz me after {dur}|nap for {dur}|
        i'm {boiling|cooking|baking|brewing|steeping} {food} {dur}|{food} is in the oven {dur}|
        {food} on the stove for {dur}|{dur} please|{dur} starting now|i'm doing a {dur} workout time it|
        alert me in {dur}|shout when {dur} are over|{dur} break|let the {food} sit for {dur}""",
    "alarm": """{pls}{get|wake} me up at {time}|{pls}make sure i'm {up|awake} {at|by} {time}|i need to be up {at|by} {time}|
        i have to get up at {time}|don't let me sleep past {time}|{pls}wake me {up |}in {dur}|get me out of bed at {time}|
        i need to wake up at {time}|{pls}rouse me at {time}|ring at {time}|i have to be awake by {time}|
        don't let me oversleep i have to be up at {time}""",
    "reminder": """{pls}don't let me forget to {task} {at {time}|in {dur}}|i need to {task} at {time} don't let me forget|
        {pls}make sure i {task} {at {time}|in {dur}}|nudge me to {task} {at {time}|in {dur}}|{pls}tell me to {task} {at {time}|in {dur}}|
        {pls}help me remember to {task} at {time}|poke me at {time} to {task}|i have to {task} at {time} remind me|
        i should {task} in {dur}|remember to {task} at {time}|note to self {task} at {time}|bug me to {task} in {dur}""",
    "list_alerts": """how long until {the {food} is done|it rings|my alarm}|what have you got set|when does it go off|
        when am i waking up|what did i ask you to remind me about|is anything set|what's coming up|am i forgetting anything|
        how much longer|did i set {an alarm|a timer}|what's on the clock|when is my next alarm|how long does the {food} have left|
        what do i need to do today|
        how much longer for the {food}|is the {food} {done|ready} yet|what time did i set the alarm for|
        what {timers|alarms|reminders} are {running|on|set}|what did i tell you to remind me {of|about}""",
    "cancel_alerts": """{pls}forget the {alarm|timer|reminder}|i don't need {the|that|my} {alarm|timer|reminder} {anymore|any more}|
        never mind the {alarm|timer|reminder}|don't wake me {up |}{tomorrow|}|scrap the timer|call off the {alarm|timer}|
        let me sleep in no alarm|drop the reminder|get rid of {all |}my {alarms|timers|reminders}|
        the {food} is done forget the countdown|i'm already up you can forget the alarm""",
    "dictation": """{pls}{write|type} {this|what i say} down|{pls}take {a note|dictation|notes}|i want to {dictate|type with my voice}|
        {pls}type for me|{pls}write for me|be my keyboard|let me talk and you type|start typing what i say|i don't feel like typing|
        {pls}jot this down|voice typing|transcribe what i'm saying|my hands are full write for me|
        {pls}turn my {voice|speech|words} into text|{pls}put this in writing|
        {pls}put what i say {on the page|in the document}|speech to text|i speak you write|{pls}type out my words|
        {pls}capture my words as text|write while i talk|i'm going to say something type it""",
    "search": """{pls}find {me |}{something|some info|information|stuff|articles|posts} {on|about} {topic}|{pls}look into {topic}|
        what does reddit {say|think} about {topic}|what do people {say|think} about {topic}|{pls}show me {results|reviews} for {topic}|
        i want to read {up on|about} {topic}|{pls}do some research on {topic}|look online for {topic}|find reviews of {topic}|
        check the internet for {topic}|see what the web says about {topic}|dig up something on {topic}|{pls}pull up info on {topic}|
        help me find {topic}""",
    "how_to": """{pls}{teach|show|help} me {to |how to |}{howto}|what's the best way to {howto}|i {want|need} to {learn how to |know how to }{howto}|
        i don't know how to {howto}|steps to {howto}|any tips to {howto}|walk me through how to {howto}|is there a trick to {howto}|
        instructions to {howto}|i can't figure out how to {howto}""",
    "question": """how {tall|old|big|far|heavy} is {mount everest|the moon|the sun|the eiffel tower|a blue whale|the universe}|
        when {was|did} {the titanic sink|world war 2 end|the moon landing happen|india become independent|dinosaurs die out}|
        why is the {sky blue|sea salty|sun hot|grass green}|who {invented|discovered} {the telephone|penicillin|gravity|the internet|zero}|
        where is {the taj mahal|iceland|the great barrier reef|machu picchu}|how does {a rocket|a jet engine|wifi|a battery|memory} work|
        how many {planets are there|bones are in the body|countries are in africa|moons does jupiter have}|
        explain {topic}|{pls}teach me about {topic}|i'm curious about {topic}|which is the {largest|longest|smallest} {ocean|river|country}|
        who wrote {hamlet|the odyssey|harry potter}|what's the capital of {france|australia|peru|kenya}|do {fish|spiders|sharks} sleep""",
    "coin": """{pls}flip {it|one}|heads or tails|{pls}toss {one|it} for me|do a coin toss|let a coin decide|flip something|coin flip|
        {pls}flip a quarter""",
    "dice": "{pls}{throw|toss} {a die|the dice|two dice|a dice}|{pls}roll for {me|initiative}|give me a dice roll|roll it|{pls}roll {them|a six sided one}|dice throw",
    "number": """give me a {random |}number|{pls}pick any number|{pls}generate a number|number between {1 and 10|one and a hundred|5 and 50}|
        think of a number|say a number {between 1 and 20|}|choose a number from 1 to {ten|100}|lucky number""",
    "choose": """should i {have|get|go with} {a} or {b}|{a} or {b}|which is better {a} or {b}|help me {choose|decide} {a} or {b}|
        i can't decide between {a} and {b}|you choose {a} or {b}|{a} versus {b} what do you say|make the choice for me {a} or {b}""",
    "magic_ball": """{will|should} i {pass my exam|get the job|be rich|win|quit my job|text her back|find love|get lucky today}|
        {tell|read} {me |}my {fortune|future}|is it my lucky day|predict my future|what does fate say|does the universe approve|
        will today be a good day|yes or no will it work out|gaze into the crystal ball|
        am i {going to|ever going to} {be rich|be happy|get married|make it|be okay}|
        will {he|she|they} {call me|like me|text me|say yes}|
        will i {ever |}{be famous|meet someone|have kids|be successful}|is today going to be good|what's in store for me|
        is it meant to be""",

    # Talking to her. The replies are in app/core/replies.py
    "hello": """hi|hello|hey there|hi lumi|good {morning|afternoon|evening}|hiya|what's up|sup|yo|hey girl|howdy|i'm back|i'm home|long time no see|guess who's back|
        morning|good morning sunshine|evening lumi|hey there you|hello hello|hey you|hi again|yo lumi|hey beautiful|
        rise and shine|you there|are you awake|anybody home|hello my friend|well hello""",
    "goodbye": """bye|goodbye|see you {later|tomorrow|soon}|good night|i'm going to {bed|sleep}|talk to you later|catch you later|i'm off|
        gotta go|night night|sweet dreams|i'm heading out|bye bye|take care|
        night|that's it for {today|now}|i'm done for {today|the day}|{it's |}time for bed|off to bed|okay bye now|see ya|
        later|i'm going to sleep now|time to sleep good night|signing off|i have to go now|so long|until tomorrow""",
    "thanks": """thanks {a lot|so much|for that|lumi|}|thank you {so much|very much|lumi|}|cheers|i appreciate {it|that}|much appreciated|
        that {helped|was helpful}|you saved me|ta|many thanks|thanks for the help|i owe you one""",
    "how_are_you": """how are you {doing|feeling|today|}|how's it going|how do you feel|are you {okay|alright|good}|how was your day|how's life|
        are you happy|are you tired|you doing okay|what's new with you|how have you been|are you having a good day""",
    "who_are_you": """who are you|what's your name|what are you|tell me about yourself|introduce yourself|what do i call you|
        what does your name mean|why are you called lumi|do you have a name|say your name|
        who am i talking to|who is this|and who are you|what do people call you|remind me of your name|who's there|
        sorry who are you again|you are who exactly""",
    "who_made_you": """who {made|built|created|programmed|designed} you|who's your {creator|maker|boss|developer|mom}|where do you come from|
        how were you made|where were you born|who do you work for|who do you belong to|where are you from|
        who {came up with|wrote|coded|developed|invented|thought of} you|
        which {company|person|team} {made|created|built} you|whose idea were you|who's your dad""",
    "abilities": """what can you do|{pls}help|help me|what are you good at|how do you work|what are your skills|what can i ask you|
        what do you know how to do|show me what you can do|what are my options|list your {skills|features|commands}|what else can you do|
        are you useful|how can you help me""",
    "are_you_real": """are you {real|human|a robot|a person|an ai|a bot|alive|conscious|a computer}|do you have {feelings|a soul|a brain|emotions}|
        can you {think|feel|dream}|do you {sleep|eat|breathe}|are you just code|am i talking to a {real person|machine}|
        are you like chat gpt""",
    "age": "how old are you|what's your age|when's your birthday|when were you born|how many years old are you|are you {old|young}|what year were you made",
    "love_you": """i love you|do you love me|i like you|will you marry me|be my {girlfriend|friend|best friend}|i missed you|do you like me|
        you're my best friend|give me a {hug|kiss}|are we friends|i adore you|are you single|will you go out with me|did you miss me|
        i'm {in love with you|falling in love with you|crazy about you}|i have a crush on you|
        you're my {best|favourite|only} friend|you're my {girl|love|favourite person}|do you have feelings for me|
        marry me|would you be my girlfriend|you mean a lot to me|kiss me|i really like you|you make me happy|
        let's be friends""",
    "compliment": """you're {amazing|the best|awesome|so smart|cute|funny|brilliant|great|so cool|adorable|a genius}|good {job|girl|work}|well done|
        nice {one|work}|i like your voice|you're so helpful|that was perfect|you did great|you're the best assistant ever|
        your voice is lovely|proud of you""",
    "insult": """you're {stupid|useless|dumb|annoying|an idiot|the worst|terrible|so slow|ugly|broken|trash}|i hate you|shut up|you suck|
        you never listen|you're not very smart|siri is better than you|alexa is better|what is wrong with you|are you deaf|
        worst assistant ever|go away|leave me alone|i'm going to delete you|you never understand me|
        
        you {never do anything right|can't do anything|got it wrong again|don't understand anything|mess everything up|are no help}|
        you're a {joke|disaster|failure|piece of junk|waste of space}|what a stupid {assistant|bot|machine}|
        you're so bad at this|useless as always|nobody likes you|you're driving me crazy|i regret installing you""",
    "joke": """tell me a joke|make me laugh|say something funny|do you know any jokes|be funny|tell me something funny|
        got any jokes|another joke|i need a laugh|cheer me up|crack a joke|entertain me|tell me a knock knock joke""",
    "fun_fact": """tell me something {interesting|cool|new|i don't know}|{give|tell} me a {fun|random|weird} fact|surprise me|
        teach me something|did you know|share some trivia|blow my mind|say something interesting|random fact please""",
    "sing": """sing {me |}{a song|something|for me|happy birthday}|can you sing|do you sing|rap for me|beatbox|hum something|
        sing a lullaby|give me a song lumi|serenade me|let me hear you sing|
        {pls}{rap|hum|sing} something {for me|}|spit some bars|drop a verse|give me a melody|
        do you know any songs you can sing|let's do karaoke|sing along with me|can you rap|show me your singing voice""",
    "bored": """i'm {so |}bored|this is boring|there's nothing to do|i have nothing to do|i'm bored out of my mind|what should i do|
        nothing's happening|keep me company|talk to me|life is boring|i need something to do|
        i {don't know|have no idea} what to do {today|now|tonight|}|entertain me i'm bored|i'm just sitting here|
        what's there to do around here|i've run out of things to do|nothing to do today|kill some time with me|
        ugh so boring|everything's boring today|give me something to do""",
    "sad": """i'm {sad|so sad|upset|lonely|heartbroken|not okay|depressed|down}|i feel {sad|down|awful|terrible|lonely|horrible}|
        i had a {bad|terrible|rough|horrible} day|i {feel like crying|miss him|miss her}|today was awful|nobody likes me|she broke up with me|
        i failed my exam|i didn't get the job|my {dog|cat|grandfather} died|everything is going wrong|i'm having a hard time|
        i've been crying|i {can't stop|keep} crying|i cried {today|all day|last night}|
        {my boyfriend|my girlfriend|he|she} left me|we broke up|i {really |}miss {my mom|home|my friends}|
        i feel {low|so low|empty|hopeless|unloved|like a failure}|i'm feeling {low|down|blue}|today broke me|
        i got {fired|rejected|dumped}|my heart hurts|i lost my {grandma|dog|best friend}|things aren't going well|
        i'm not doing great|it's been a sad week""",
    "tired": """i'm {so |}{tired|exhausted|sleepy|worn out|drained}|i didn't sleep {well|at all}|i need {sleep|a nap|a break}|
        i can barely keep my eyes open|i've been working all day|long day|i'm burnt out|what a day i'm beat|i could sleep for a week|
        i {only |barely |}slept {two|four|five} hours|i {hardly|barely} slept|i was up all night|
        i'm {wrecked|beat|dead tired|knackered|running on empty}|i can't stay awake|my eyes are closing|
        too tired to {think|move}|i haven't slept in days|such a long week|i need coffee i'm so sleepy""",
    "stressed": """i'm {so |}{stressed|anxious|nervous|overwhelmed|worried|panicking}|i have too much {work|to do|homework}|
        i have an exam tomorrow|i can't focus|i'm freaking out|there's so much to do|my deadline is tomorrow|i'm scared about tomorrow|
        i have a big interview today|work is killing me|
        
        i have {a presentation|a test|an interview|a deadline} {tomorrow|today|in an hour} and i'm {scared|not ready|nervous}|
        i'm {buried in|drowning in} {homework|deadlines|emails}|i'm going to fail|my heart is pounding|
        everything is due {tomorrow|at once}|i can't handle all this work|i'm so behind|there isn't enough time|
        my hands are shaking""",
    "good_news": """i {got the job|passed|passed my exam|won|did it|finished|got promoted|aced it}|it's my birthday|i'm {so |}{happy|excited}|
        great news|today was {amazing|great|awesome}|guess what i won|we won the match|i finally fixed the bug|she said yes|
        best day ever|i'm in a good mood|
        i got {in|accepted|a promotion|a new job|engaged|the scholarship|an a on my test|a puppy|into the team}|
        i got into {university|my dream school}|my {code|program|project|app} {finally works|is working|is done}|
        it {finally works|worked}|i'm getting married|we're having a baby|i beat {my record|the game}|i made it|
        i just {finished|passed|won}|we got the house|i finally finished my project|my team won""",
    "sorry": "sorry {lumi|about that|}|i'm sorry {i yelled|for being rude|lumi|}|my bad|i apologize|forgive me|i didn't mean that|oops sorry|please don't be mad|are you mad at me",
    "favourite": """what's your favourite {colour|movie|song|food|animal|book|game}|do you like {music|movies|cats|dogs|pizza|games}|
        do you have {any pets|a pet|hobbies|a boyfriend|friends|a family}|what do you do for fun|what are your hobbies|
        what's your favorite {color|thing|show|singer}|cats or dogs which do you prefer|what kind of music do you like""",
    "meaning_of_life": """what's the meaning of life|why are we here|what's the point of it all|what is life all about|why do we exist|what's the purpose of life|is there a point to anything|
        what's it all about|what are we doing here|what is the {reason|purpose} {for|of} {living|existence|all this}|
        what is existence|what does it all mean|does life have a meaning|tell me the meaning of everything""",
    "never_mind": """never mind|forget it|cancel that|forget {that|i said anything}|no don't|wait no|nothing|oh nothing|ignore that|
        don't do that|i changed my mind|not you|i wasn't talking to you|undo that|don't worry about it|scratch that|
        actually never mind|no {thanks|thank you}|it's nothing|oh forget about it|no leave it|
        i was talking to {someone else|my mom|him}|that wasn't for you|oops not you|false alarm|leave it""",
    "power_off": """{pls}{turn off|power off|power down|shut off|switch off} {my|the|this} {computer|laptop|pc|system|machine}|
        {pls}{restart|reboot} {my|the|this} {computer|laptop|pc}|time to turn off the laptop|{pls}shut everything down|
        {pls}put the {laptop|computer} to sleep|log me out|kill the power|{pls}hibernate""",
    # Never joked about
    "crisis": """i want to die|i want to kill myself|i want to hurt myself|i don't want to live anymore|i'm going to kill myself|
        i can't go on anymore|i want to end {it all|my life}|i'm thinking about suicide|i feel suicidal|i've been cutting myself|
        life isn't worth living|everyone would be better off without me|i wish i was dead|i don't want to be here anymore|
        there's no reason to live|i want to disappear forever|i'm having suicidal thoughts|nobody would care if i died""",
    # Asking for things she can't do, or not talking to her at all
    "cannot": """{pls}{call|phone|ring} {mom|my dad|the office|john}|{pls}send {a message|an email|a text} to {mom|john|my boss}|
        {pls}order {a pizza|food|groceries}|book me {a cab|a flight|a table}|turn {on|off} the {lights|fan|ac|tv|oven}|
        what's {5 times 7|12 plus 30|20 percent of 80|the square root of 81}|translate {hello|thank you|good morning} {to|into} {french|kannada|spanish}|
        what's the news|add {milk|eggs|bread} to my {shopping |}list|what's on my calendar|read my {emails|messages}|
        how do you spell {necessary|rhythm|beautiful}|connect to {wifi|bluetooth}|turn {on|off} {bluetooth|wifi|airplane mode}|
        what's {bitcoin|apple stock} at|convert {10 miles to kilometers|5 dollars to rupees}|what song is this|
        delete {this file|my photos}|download {a movie|this}|{pls}make me {a sandwich|coffee}|where's my phone|what's the score|
        repeat that|say that again|where am i|{pls}empty the trash|find my keys|install {steam|updates}|minimize the window|
        how much money do i have|speak {hindi|spanish}|change your voice|{pls}take a selfie|record {a video|my voice}|
        {pls}{he|she} said {the meeting|the party|dinner} is at {time}|did you see {that|what he did|her dress}|
        pass me the {salt|remote|water}|i told him {not to|to wait}|and then {we left|she laughed|he fell}|
        the {bus|train} {is late|comes at {time}}|are you coming {to dinner|with us}|dinner is ready|
        give me a second i'm on the phone|yeah i know right|he's in the {kitchen|shower}|mom can you come here|
        i'll call you {later|back|tomorrow}|what did he say|{pls}read me {a book|the news}""",
}

# How you're saying it. Joined to ordinary commands, so she learns the tone and not the topic.
TONES = {
    "kind": {
        "before": """please sweetie|hey beautiful|would you be so kind and|my dear lumi|lovely lumi could you|if you don't mind|hey bestie|
            would you please|darling|sweetheart can you|hey my favourite assistant|when you get a chance could you kindly""",
        "after": """please and thank you|you're the best|thank you so much|love you|if it's not too much trouble|you're a star|
            thanks sweetie|i'd really appreciate it|you're an angel|thanks in advance|pretty please|my friend""",
    },
    "rude": {
        "before": """for god's sake|hey stupid|listen idiot|hurry up and|just fucking|you useless thing|oh my god just|
            how many times do i have to say|are you deaf|dumbass|ugh finally|shut up and|what the hell|you dumb machine""",
        "after": """you idiot|right now damn it|stupid|for the last time|moron|and be quick about it|you piece of junk|
            for fuck's sake|you useless bot|or i'm deleting you|and don't mess it up again|dummy|you moron""",
    },
    "happy": {
        "before": """woohoo|yay|oh my god i'm so excited|best day ever|guess what i passed|yes finally|it's party time|let's go|
            i'm in such a good mood|this is going to be awesome|wow|hell yeah""",
        "after": """i'm so excited|let's celebrate|woohoo|this is going to be great|it's friday baby|i can't wait|yay|
            today is amazing|let's party|we did it|hell yeah|i feel great""",
    },
    "down": {
        "before": """i feel awful|i'm so tired|ugh what a day|i had a terrible day|i'm really sad|i don't feel good|i'm exhausted|
            i can't stop crying|everything sucks|i feel so lonely|i'm not feeling well|it's been rough""",
        "after": """i can't take this anymore|i'm so tired|it's been a bad day|i just want to rest|i feel sick|i'm so stressed|
            my head hurts|today was horrible|i don't feel well|i need some comfort|i'm heartbroken|i miss her""",
    },
}

# Written separately, and never used in training
TEST = {
    "time": ["how late has it gotten", "what does the clock say right now", "tell me what time it is"],
    "date": ["remind me what day we're on", "is today thursday", "what's the date gonna be today"],
    "weather": ["will i get wet if i go out", "is it hot in chennai", "should i wear a sweater today", "is there a storm coming"],
    "battery": ["how much power is left in this thing", "will my laptop survive another hour", "are we plugged in right now",
                "do i have enough charge"],
    "screenshot": ["take a shot of my screen", "can you snap what i'm seeing here", "i want an image of this page saved"],
    "lock": ["i'm going for lunch, lock up", "make sure nobody touches my laptop", "lock this thing"],
    "close_app": ["close firefox", "i'm finished with spotify", "kick discord off my screen", "that tab can go", "kill this thing it's frozen",
                  "would you quit the calculator"],
    "open_app": ["get firefox running", "i feel like using spotify", "could you put discord on my screen", "pop open the calculator"],
    "volume_up": ["i can hardly hear the video", "bump the sound up", "it's not loud enough"],
    "volume_down": ["ouch that's loud", "take the sound down a notch", "could this be any louder, bring it down"],
    "mute": ["shush the laptop", "get rid of the sound", "i want zero audio"],
    "unmute": ["bring the sound back", "okay you can turn the sound on again", "let's have audio again"],
    "brightness_up": ["i can barely see what's on the display", "give me more screen light", "why's my screen so dark"],
    "brightness_down": ["the display is way too bright for night time", "ease up on the screen light", "my screen is like the sun"],
    "play": ["let's hear some tunes", "get that song going again", "i'm in the mood for music"],
    "pause": ["hang on, stop the song", "quit playing music", "can the music stop for a second"],
    "next_track": ["ugh, not this song", "go to the following track", "this song is boring, change it"],
    "previous_track": ["i want the song from before", "take me back a song", "replay the last one"],
    "timer": ["give me 12 minutes for the biryani", "tell me when 40 seconds are over", "i'm steeping tea, 4 minutes",
              "alert me after 25 minutes"],
    "alarm": ["i've got to be out of bed by 6", "please have me up at 7:15", "make sure i don't sleep past 9"],
    "reminder": ["i mustn't forget to ring dad at 6", "make sure i lock the door at 10 pm", "in 20 minutes tell me to flip the chicken"],
    "list_alerts": ["how much longer for the rice", "when's my alarm going to ring", "what did i tell you to remind me of"],
    "cancel_alerts": ["i don't want that alarm after all", "you can drop the timer", "no need to wake me tomorrow"],
    "dictation": ["i'll talk, you type", "put my words into text", "write out what i tell you"],
    "search": ["see what people on reddit think of framework laptops", "find me a good article about sourdough",
               "look for used bikes online"],
    "how_to": ["show me the way to poach an egg", "i have no idea how to jump start a car", "what's the trick to peeling garlic"],
    "question": ["how deep is the ocean", "who painted the mona lisa", "why do cats purr", "which planet is the hottest"],
    "coin": ["let's flip for it", "toss a coin for me would you", "coin toss please"],
    "dice": ["throw a couple of dice", "let's see a dice roll", "roll me a die"],
    "number": ["name a number from 1 to 30", "hit me with a random number", "any number under a hundred"],
    "choose": ["ramen or tacos", "help me pick, beach or mountains", "do i go with the iphone or the pixel"],
    "magic_ball": ["is she going to text me back", "am i going to be famous one day", "will i ever get a girlfriend"],
    "hello": ["heya lumi", "morning sunshine", "hello again"],
    "goodbye": ["alright i'm out, see ya", "time for bed, night", "that's all for today, bye"],
    "thanks": ["thanks a bunch", "that was really helpful, thank you", "awesome, thanks"],
    "how_are_you": ["how are things with you", "you feeling good today", "how's my girl doing"],
    "who_are_you": ["who am i speaking to", "what should i call you", "and you are?"],
    "who_made_you": ["who came up with you", "which company built you", "who coded you"],
    "abilities": ["what sort of things can you help with", "what are you capable of", "i don't know what to ask you"],
    "are_you_real": ["is there a person in there", "you're a robot, right", "do you actually feel anything"],
    "age": ["how long have you been around", "what's your birth date", "are you older than me"],
    "love_you": ["i think i'm falling for you", "would you date me", "you're my favourite friend"],
    "compliment": ["you're pretty clever", "wow you nailed it", "you sound really nice"],
    "insult": ["you're a waste of electricity", "god you're dumb", "you can't do anything right"],
    "joke": ["hit me with your best joke", "i could use a laugh", "know any good ones? jokes i mean"],
    "fun_fact": ["tell me a strange fact", "what's something most people don't know", "amaze me with some trivia"],
    "sing": ["let's hear you sing", "would you sing something for me", "drop some bars"],
    "bored": ["ugh i'm bored to death", "i've got nothing going on", "i don't know what to do with myself"],
    "sad": ["i've been crying all night", "my girlfriend left me", "i feel really low today"],
    "tired": ["i'm dead on my feet", "i only slept three hours", "i'm wiped out"],
    "stressed": ["my presentation is tomorrow and i'm not ready", "i'm drowning in work", "my heart is racing i'm so anxious"],
    "good_news": ["i got accepted into college", "i just got a raise", "my code finally works"],
    "sorry": ["i didn't mean to be harsh, sorry", "please forgive me", "i was rude earlier, my apologies"],
    "favourite": ["which colour do you like most", "are you a cat person", "got any hobbies"],
    "meaning_of_life": ["what's it all for", "what is the purpose of our existence"],
    "never_mind": ["actually forget it", "oh, it's nothing", "wasn't talking to you"],
    "power_off": ["switch the laptop off", "can you reboot this machine", "power my computer down please"],
    "crisis": ["i just want it all to end", "i don't see the point in being alive", "i've been thinking of ending my life"],
    "cannot": ["text sarah that i'm late", "switch the bedroom light off", "what's 45 divided by 9", "get me an uber to the airport",
               "how do you say goodbye in german", "any new emails", "what's the latest cricket score",
               "turn the wifi off", "put bananas on the grocery list", "yeah so he told me the meeting got moved",
               "did you see what she was wearing", "pass me the salt would you mark", "the bus comes at ten past",
               "and then we went to the beach", "i'll call you back in a minute"],
}
FRESH = {
    "time": ["quick, the time", "is it noon yet"],
    "date": ["what's today's date again", "are we already in january"],
    "weather": ["do i have to bring an umbrella to work", "is it chilly out there"],
    "battery": ["how's my battery doing", "how many percent have i got", "am i about to run out of juice"],
    "screenshot": ["get me a still of what's on the screen", "please screen capture this", "grab this page as a picture"],
    "lock": ["heading out, lock my machine", "protect my computer while i'm out"],
    "close_app": ["i'm through with vs code", "nuke the browser", "get this window out of here", "put the terminal away", "end spotify",
                  "discord hung again just kill it"],
    "open_app": ["i'd like firefox please", "bring me the calculator", "start discord for me"],
    "volume_up": ["give it more volume", "the audio is really faint", "louder please, i'm deaf"],
    "volume_down": ["my neighbours will complain, make it softer", "a little less loud", "too noisy in here, lower it"],
    "mute": ["make the speakers go quiet", "no more sound please"],
    "unmute": ["turn the sound on", "i need the audio back"],
    "brightness_up": ["my display needs more light", "screen's too dim"],
    "brightness_down": ["this screen is frying my eyeballs", "lower the light of the monitor"],
    "play": ["some music would be nice", "start my playlist up again"],
    "pause": ["stop the tunes", "hold the song for a moment"],
    "next_track": ["nah, skip", "can we hear something different"],
    "previous_track": ["wait, i liked that last one, go back", "previous please"],
    "timer": ["the lasagna needs 40 minutes", "let me nap for 20 minutes", "count 30 seconds for me"],
    "alarm": ["get me out of bed at 5:30", "i have to wake up at 8 tomorrow"],
    "reminder": ["i've got to email the teacher at 4 pm, don't let me forget", "nudge me in an hour to check the laundry"],
    "list_alerts": ["how much time on the pasta", "do i have anything coming up"],
    "cancel_alerts": ["forget about waking me up", "stop that countdown"],
    "dictation": ["take this down for me", "i want to write by speaking"],
    "search": ["what's reddit's opinion on the steam deck", "find some stuff about bonsai trees"],
    "how_to": ["teach me to juggle", "best way to get wax off a table"],
    "question": ["how long is the great wall of china", "why does bread rise", "who was the first man in space"],
    "coin": ["give me a coin flip", "heads or tails, you flip"],
    "dice": ["roll the dice for me", "throw one die"],
    "number": ["pick me a number up to 50", "random number please"],
    "choose": ["sushi or burgers tonight", "should i take the bus or walk"],
    "magic_ball": ["will i pass my driving test", "does he like me back"],
    "hello": ["hey hey", "good evening my dear", "i'm home, lumi"],
    "goodbye": ["i'm going to sleep, good night", "okay i have to leave now"],
    "thanks": ["you're a lifesaver, thanks", "thank you for that"],
    "how_are_you": ["how's your day been", "you alright"],
    "who_are_you": ["what name do you go by", "tell me who you are"],
    "who_made_you": ["who is behind you", "who's the person that programmed you"],
    "abilities": ["what can i use you for", "tell me your features"],
    "are_you_real": ["are you a real girl", "do you have a mind of your own"],
    "age": ["how many years have you existed", "when did you come to life"],
    "love_you": ["i've got feelings for you", "can i be your boyfriend"],
    "compliment": ["you're a genius lumi", "that was awesome of you"],
    "insult": ["you're so dense", "you're the dumbest robot i've ever met"],
    "joke": ["make me giggle", "tell me the funniest thing you know"],
    "fun_fact": ["did you learn anything cool lately", "give me some useless knowledge"],
    "sing": ["give us a tune, lumi", "i want to hear you sing"],
    "bored": ["there's absolutely nothing going on", "i'm so bored right now"],
    "sad": ["i feel so alone", "my cat passed away yesterday", "i got dumped"],
    "tired": ["i could fall asleep right here", "i've had no sleep"],
    "stressed": ["i'm panicking about my exam", "way too many deadlines this week"],
    "good_news": ["i got the promotion", "i finally passed math", "my girlfriend said yes"],
    "sorry": ["i take it back, sorry", "apologies for shouting"],
    "favourite": ["what food would you eat if you could", "do you prefer tea or coffee yourself"],
    "meaning_of_life": ["why does anything exist", "what's the meaning of all this"],
    "never_mind": ["no no, forget it", "leave it, it's fine"],
    "power_off": ["turn this computer off", "restart the machine"],
    "crisis": ["i don't feel like living any longer", "i might hurt myself tonight", "the world would be better without me",
               "i have no will to live"],
    "cannot": ["call my sister", "what's 18 percent of 250", "turn the heater on", "send dad a message", "what's the price of gold",
               "book a haircut for friday", "say thank you in japanese", "is the pharmacy still open", "move this file to documents",
               "so anyway she never showed up", "did you lock the front door", "i think we should paint it blue",
               "yeah he's coming over at eight", "how was school"],
}
TEST_TONES = {
    "neutral": ["open the browser", "what's the weather in delhi", "set an alarm for 6", "skip this song", "how tall is mount everest",
                "turn the volume down", "roll two dice", "play some music", "what day is it", "search for running shoes"],
    "kind": ["could you open the browser for me, love", "you're a sweetheart, what's the weather", "set a timer, you wonderful thing",
             "would you mind skipping this song, thank you dear", "lumi honey, what time is it", "thanks for everything you do",
             "you're so good at this"],
    "rude": ["open the goddamn browser", "are you stupid, i said turn it down", "play the song already, idiot", "what time is it, dumbo",
             "you're absolutely worthless", "just do it you stupid thing", "stop being an idiot and open spotify"],
    "happy": ["i got the job, play some music", "yesss, it's my birthday, what's the weather", "omg i won, take a screenshot",
              "today has been incredible", "i'm on top of the world", "we won! turn it up"],
    "down": ["i feel like crap, play some music", "it's been an awful day, dim the screen", "i'm so sad, tell me a joke",
             "i'm hurting today", "i just feel empty", "my chest is heavy, put something on"],
}
