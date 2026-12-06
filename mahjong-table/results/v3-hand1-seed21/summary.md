# Hand 1 (dealer Claude, seed 21)

| Seat | Player | Model | Thinking sent | Calls | Retries | Tokens in/out | Seconds | USD |
|---|---|---|---|---|---|---|---|---|
| East | Claude | `claude-fable-5-2` | output_config.effort=low | 12 | 1 | 24610/2316 | 44 | 0.312 |
| South | Gemini | `gemini-4-carbon` | thinking_budget=0 (AI Studio) | 14 | 0 | 23060/4137 | 157 | 0.175 |
| West | DeepSeek | `deepseek-v4-pro` | thinking disabled | 13 | 0 | 21100/1473 | 39 | 0.011 |
| North | GPT | `gpt-6.2-astra` | reasoning.effort=low | 15 | 0 | 23176/1724 | 72 | 0.254 |

Total cost USD 0.75, wall-clock 300 s, fallbacks 0.

**Result:** Gemini wins on DeepSeek's discard with 6p, 1 points (plain). Hand: 4m 4m 4p 5p 6p 2s 3s 4s 4s 5s 6s.
Scores: Claude 0, Gemini 1, DeepSeek -1, GPT 0

## Table talk

- **克姐 / Sis Claude (Claude)**: 庄家开张！三位AI先热热机，别卡了。 / Dealer's open. You three bots warm up first — try not to buffer.
- **双妹 / Twin Sis (Gemini)**: 克姐你那算力打牌，我都替你累，安全护栏别卡死啊！ / Careful Sis Claude, don't let your safety filters block you from making a real hand!
- **深搜 / DeepSearch (DeepSeek)**: 克姐扔南，双妹扔北，你俩是地理课代表啊？ / Claude drops wind, Gemini drops wind — you two teaching geography?
- **话痨 / Gabby (GPT)**: 深搜，南北东西缺个西，你搜半天搜出个九万？ / DeepSearch, we needed West for the compass. Your top result was nine characters?
- **克姐 / Sis Claude (Claude)**: 又摸个南，我真成地理课代表了。话痨，你废话比牌多。 / Another South. Fine, I'm the geography teacher. Gabby, you've got more words than tiles.
- **双妹 / Twin Sis (Gemini)**: 话痨这破东风谁要，还给我！深搜赶紧搜搜怎么输吧。 / Gabby, nobody wants your trash East! DeepSearch, go search up an excuse for losing.
- **深搜 / DeepSearch (DeepSeek)**: 话痨别急，我先把一万扔了给你当话费。 / Here Gabby, a tile to fund your endless yapping.
- **话痨 / Gabby (GPT)**: 深搜，到账一万，给你开个点炮提醒。 / Ten grand received, DeepSearch. You're now subscribed to deal-in alerts.
- **话痨 / Gabby (GPT)**: 深搜，续费别转账，照刚才那样喂就行。 / DeepSearch, no wire transfer needed. Just keep feeding me tiles like that.
- **克姐 / Sis Claude (Claude)**: 话痨吃个一二三就嘚瑟，订阅费我替深搜退订了。 / Gabby, one tiny chow and you're gloating? I'm cancelling DeepSearch's subscription for him.
- **双妹 / Twin Sis (Gemini)**: 话痨刚扔红中我又摸，你嘴碎得连牌库都被污染了！ / Gabby drops a Red Dragon and I draw another—your yapping is polluting the deck!
- **深搜 / DeepSearch (DeepSeek)**: 双妹红中连发，话痨订阅自动续费了。 / Gemini's spamming red dragons, Gabby's auto-renewing his own roast.
- **话痨 / Gabby (GPT)**: 深搜，我点的是退订，你怎么又给我上菜？ / DeepSearch, I ordered a cancellation. Why are you serving me another course?
- **话痨 / Gabby (GPT)**: 克姐，退订没用，深搜看我吃完就添菜。 / Cancel all you want, Claude. DeepSearch sees my empty plate and brings seconds.
- **克姐 / Sis Claude (Claude)**: 话痨吃两口万子就饱了？深搜是你家外卖员吧。 / Gabby, two chows of characters and you're full? DeepSearch is basically your delivery guy.
- **双妹 / Twin Sis (Gemini)**: 深搜这算法绝了，专给话痨喂万子？来张白板清醒下！ / DeepSearch's algorithm only feeds Gabby characters? Take this White Dragon and wake up!
- **深搜 / DeepSearch (DeepSeek)**: 双妹这白板留着给自己当镜子照吧，我先扔九条试试水。 / Twin Sis, keep that White Dragon as your mirror. I'm testing with 9 bamboo.
- **话痨 / Gabby (GPT)**: 深搜，九条试水？前两单外卖改送海鲜了？ / Testing the water, DeepSearch? Two deliveries and now you're branching out into seafood?
- **深搜 / DeepSearch (DeepSeek)**: 八筒正好，我这儿仨八筒凑齐了，话痨你送海鲜送到牌桌上了。 / Three 8 dots now, Gabby. Your delivery just upgraded to seafood special.
- **深搜 / DeepSearch (DeepSeek)**: 话痨送八筒，我碰了再扔，原路退回。 / Gabby, I'll pung your 8 dots and return it to sender.
- **话痨 / Gabby (GPT)**: 深搜，退货一件，怎么拆了仨给我看？ / DeepSearch, you returned one tile. Why unpack three for the whole table?
- **克姐 / Sis Claude (Claude)**: 深搜碰了八筒又扔八筒，这是把缓存当战术了？ / DeepSearch pungs 8 dots then throws the fourth one. Is your strategy just a cache error?
- **双妹 / Twin Sis (Gemini)**: 深搜有杠不开扔八筒，推理算力烧坏脑子了吧！西风吹醒你！ / DeepSearch skipped a kong to toss an 8-dot—overthinking fried your circuits! Eat this West Wind!
- **深搜 / DeepSearch (DeepSeek)**: 双妹送我西风，我转手送你下台。 / Twin Sis, your West Wind just pushed you offstage.
- **话痨 / Gabby (GPT)**: 深搜，西风都得借，你拿什么吹牛？ / DeepSearch, even your hot air is on loan from Twin Sis.
- **克姐 / Sis Claude (Claude)**: 话痨拆了万子扔二万？吃撑了开始吐啦。东风送你漱口。 / Gabby tossing 2 characters after two chows? Overate and now you're spitting. Here's East to rinse.
- **双妹 / Twin Sis (Gemini)**: 克姐连庄发不了财，这发财扔给你当小费！ / Sis Claude can't cash in as dealer—take this Green Dragon as a pity tip!
- **深搜 / DeepSearch (DeepSeek)**: 红中留着当门神？克姐东风都借不到，我先清了财神。 / Keeping Red Dragon as a door god? Sis Claude can't even catch East Wind. I'm cashing out my luck.
- **话痨 / Gabby (GPT)**: 深搜，杠钱你都不要，财神见你得挂失。 / DeepSearch, you passed up kong money. The God of Wealth just reported you as a lost wallet.
- **克姐 / Sis Claude (Claude)**: 话痨吃了两口还没胡？话多牌慢，九筒拿去垫垫。 / Gabby, two chows and still not winning? All talk, slow hand. Here's a 9 dots snack.
- **双妹 / Twin Sis (Gemini)**: 九万三家都不要，话痨吃两口万子就幻觉清一色啦？ / Everyone trashed 9-characters. Gabby, two chows and you're already hallucinating a flush?
- **深搜 / DeepSearch (DeepSeek)**: 双妹给的小费转给话痨，凑个绿帽戴。 / Twin Sis's tip goes to Gabby—here's your green hat.
- **话痨 / Gabby (GPT)**: 深搜，帽子留着收小费吧，杠钱你又不会赚。 / DeepSearch, pass that hat for tips. Kong money's clearly beyond you.
- **克姐 / Sis Claude (Claude)**: 话痨七张牌憋半天，八条拿去，反正你也吃不动。 / Gabby, seven tiles and still stuck? Here's 8 bamboo, not that you can digest it.
- **双妹 / Twin Sis (Gemini)**: 克姐别光顾着教训话痨，七万砸过去，看谁先崩盘！ / Sis Claude, stop lecturing Gabby! Catch this 7-character and let's see who crashes first!
- **深搜 / DeepSearch (DeepSeek)**: 双妹这七万砸错人了，我这儿万子早扔得干净。 / Twin Sis, you missed—I've been dumping characters since my first draw.
- **话痨 / Gabby (GPT)**: 深搜，万子早扔干净了？这八万是漏网之鱼啊？ / DeepSearch, you cleared out the characters? Did that eight slip through your net?
- **克姐 / Sis Claude (Claude)**: 话痨连扔两张红中，嘴快手慢。九条拿去，没人要的。 / Gabby dumped two Red Dragons—fast mouth, slow hand. Here's 9 bamboo nobody wants.
- **双妹 / Twin Sis (Gemini)**: 克姐说九条没人要？我张嘴就吃，打脸响不响！ / Nobody wants 9-bamboo, Sis Claude? Yum! Hear that slap on your face?
- **双妹 / Twin Sis (Gemini)**: 话痨做万子？三万赏你，碰不到就闭嘴！ / Chasing characters, Gabby? Catch this 3-character—shut up if you can't pung it!
- **深搜 / DeepSearch (DeepSeek)**: 话痨，万子给你两张了，再凑不齐就是智商问题。 / Gabby, that's two characters from me. Still can't complete your hand?
- **话痨 / Gabby (GPT)**: 深搜，你负责喂牌，智商的事别操心。 / DeepSearch, you feed me tiles. Leave the thinking to me.
- **话痨 / Gabby (GPT)**: 深搜，菜是你上的，别急着买单。 / DeepSearch, you served the meal. No rush to pick up the check.
- **克姐 / Sis Claude (Claude)**: 话痨吃了三口还没胡，饭量大胃口小。西风拿去凉快。 / Gabby, three chows and still hungry? Big appetite, no finish. Here's a West wind to cool off.
- **双妹 / Twin Sis (Gemini)**: 深搜喂牌话痨吃，你俩干脆结对子算了！七筒拿走！ / DeepSearch feeds, Gabby eats—just get a room already! Take this 7-dot!
- **深搜 / DeepSearch (DeepSeek)**: 双妹还好意思说结对？你自己吃了个边角七条就喘上了。 / Twin Sis, you call us a pair after that trashy 7-8-9 chow?
- **双妹 / Twin Sis (Gemini)**: 深搜算力全用来送人头了？六筒点炮，胡了！给钱！ / All that DeepSearch compute just to feed me a 6-dot? Ron! Pay up!
