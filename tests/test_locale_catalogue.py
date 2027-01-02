"""Independent coverage for retained MIR research locale entries."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
LOCALE_ROOT = ROOT / "source" / "locale"
PUBLISHED_B6_ARCHIVE_SHA256 = "B6EB9430056ABD384DB00F94929FE7DAC0A37441ACF4BC277946689682628852"
RECIPE_PRODUCTIVITY_NAME_KEY = "more-infinite-research.recipe_productivity"
RECIPE_PRODUCTIVITY_ENGLISH_NAME = "Recipe productivity"
# Locales with all current English keys translated and reviewed.
REVIEWED_COMPLETE_LOCALES = {
    'af', 'ar', 'be', 'bg', 'ca', 'cs', 'da', 'de', 'el', 'eo', 'es-ES',
    'et', 'eu', 'fa', 'fi', 'fil', 'fr', 'fy-NL', 'ga-IE', 'he', 'hr', 'hu',
    'id', 'is', 'it', 'ja', 'ka', 'kk', 'ko', 'lt', 'lv', 'nl', 'no',
    'pl', 'pt-BR', 'pt-PT', 'ro', 'ru', 'sk', 'sl', 'sq', 'sr', 'sv-SE', 'th',
    'tr', 'uk', 'vi', 'zh-CN', 'zh-TW',
}
# Explicitly reviewed science-pack tooltips correct literal mistranslations while the
# old v4.7.3 option-help hash still checks the original translations.
ACCEPTED_OPTION_HELP_CORRECTIONS = {
    'zh-CN': {
        'mir-science-pack-ingredient-policy-space': (
            '有太空科技包时将其加入研究。简单提高火箭发射后的难度。',
            '添加空间科学（如果有）。简单的火箭后难度增加。',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            '有太空科技包和钷科技包时将其加入研究。最适合《太空时代》极后期持续消耗科技包的研究。',
            '添加空间和钷科学（如果有）。最适合太空时代晚期的研究水槽。',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            '使用当前模组组合中存在的全部官方基础游戏和《太空时代》科技包。',
            '使用当前模组集中存在的每个官方基地和太空时代科学包。',
        ),
        'mir-science-pack-ingredient-policy-configured': (
            '使用各项生成科技所配置的科技包，不添加可选科技包。MIR 默认选项。',
            '使用每种生成技术的配置科学包，无需可选的成分扩展。米尔默认值。',
        ),
    },
    'zh-TW': {
        'mir-science-pack-ingredient-policy-space': (
            '有太空科技包時將其加入研究。簡單提高火箭發射後的難度。',
            '加入空間科學（如果有）。簡單的火箭後難度增加。',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            '有太空科技包與鉕科技包時將其加入研究。最適合《太空時代》極後期持續消耗科技包的研究。',
            '添加空間和釩科學（如果有）。最適合太空時代晚期的研究水槽。',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            '使用目前模組組合中存在的全部官方基礎遊戲與《太空時代》科技包。',
            '使用目前模組集中存在的每個官方基地和太空時代科學包。',
        ),
        'mir-science-pack-ingredient-policy-configured': (
            '使用各項生成科技所設定的科技包，不加入選用科技包。MIR 預設選項。',
            '使用每種生成技術的配置科學包，無需可選的成分擴展。米爾預設值。',
        ),
    },
    'tr': {
        'mir-science-pack-ingredient-policy-space': (
            'Mevcutsa uzay bilim paketini ekler. Roket sonrası zorluğu artırmanın basit bir yoludur.',
            'Mümkün olduğunda uzay bilimini ekleyin. Roket sonrası basit bir zorluk artışı.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Mevcutsa uzay ve prometyum bilim paketlerini ekler. Uzay Çağı’nın çok ileri aşamalarında bilim paketlerini sürekli tüketen araştırmalar için en uygundur.',
            'Mümkün olduğunda boşluk ve prometyum bilimi ekleyin. Çok geç dönem Uzay Çağı araştırma batakları için en iyisi.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Mevcut mod seçiminde bulunan tüm resmî temel oyun ve Uzay Çağı bilim paketlerini kullanır.',
            'Mevcut mod setinde bulunan tüm resmi temelleri ve Uzay Çağı bilim paketlerini kullanın.',
        ),
    },
    'uk': {
        'mir-science-pack-ingredient-policy-space': (
            'Додає космічний науковий пакет, якщо він доступний. Простий спосіб підвищити складність після запуску ракети.',
            'Додайте космічну науку, якщо доступно. Просте збільшення складності після ракети.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Додає космічні та прометієві наукові пакети, якщо вони доступні. Найкраще для досліджень у дуже пізній грі Space Age, що постійно споживають наукові пакети.',
            'Додайте науку про космос і прометій, якщо доступно. Найкраще підходить для дослідницьких раковин пізньої космічної ери.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Використовує всі офіційні наукові пакети основної гри та Space Age, наявні в поточному наборі модів.',
            'Використовуйте кожну офіційну базу та науковий пакет космічної ери, які існують у поточному наборі модів.',
        ),
    },
    'pt-PT': {
        'mir-science-pack-ingredient-policy-space': (
            'Adiciona pacotes científicos espaciais quando disponíveis. Uma forma simples de aumentar a dificuldade após o lançamento do foguetão.',
            'Adicione ciência espacial quando disponível. Um simples aumento de dificuldade pós-foguete.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Adiciona pacotes científicos espaciais e de promécio quando disponíveis. Ideal para investigações muito avançadas de Space Age que consomem continuamente pacotes científicos.',
            'Adicione espaço e ciência de promécio quando disponível. Melhor para sumidouros de pesquisa muito avançados da Era Espacial.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Utiliza todos os pacotes científicos oficiais do jogo base e de Space Age disponíveis no conjunto de mods atual.',
            'Use todas as bases oficiais e pacotes científicos da Era Espacial que existem no conjunto de mods atual.',
        ),
    },
    'da': {
        'mir-science-pack-ingredient-policy-space': (
            'Tilføjer rumforskningspakker, når de er tilgængelige. En enkel måde at øge sværhedsgraden efter raketopsendelsen.',
            'Tilføj rumvidenskab, når det er tilgængeligt. En simpel post-raket sværhedsgrad stigning.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Tilføjer rum- og promethiumforskningspakker, når de er tilgængelige. Bedst til omfattende forskning med vedvarende pakkeforbrug i den sene del af Space Age.',
            'Tilføj plads og promethiumvidenskab, når det er tilgængeligt. Bedst til forskning i meget sen rumalder.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Bruger alle officielle forskningspakker fra grundspillet og Space Age, som findes i den aktuelle modkombination.',
            'Brug alle officielle base- og rumaldervidenskabspakker, der findes i det aktuelle modsæt.',
        ),
    },
    'no': {
        'mir-science-pack-ingredient-policy-space': (
            'Legger til romforskningspakker når de er tilgjengelige. En enkel måte å øke vanskelighetsgraden etter rakettoppskytingen.',
            'Legg til romvitenskap når tilgjengelig. En enkel post-rakett-vanskelighetsøkning.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Legger til rom- og promethiumforskningspakker når de er tilgjengelige. Best for omfattende forskning med vedvarende pakkeforbruk i den sene delen av Space Age.',
            'Legg til plass og promethiumvitenskap når det er tilgjengelig. Best for synker i svært sen romalder.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Bruker alle offisielle forskningspakker fra grunnspillet og Space Age som finnes i det gjeldende modsettet.',
            'Bruk alle offisielle base- og romaldervitenskapspakker som finnes i det gjeldende modsettet.',
        ),
    },
    'fi': {
        'mir-science-pack-ingredient-policy-space': (
            'Lisää avaruustiedepaketit, jos ne ovat saatavilla. Yksinkertainen tapa nostaa vaikeustasoa raketin laukaisun jälkeen.',
            'Lisää avaruustieteitä, jos saatavilla. Yksinkertainen raketin jälkeinen vaikeuslisäys.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Lisää avaruus- ja prometiumtiedepaketit, jos ne ovat saatavilla. Sopii hyvin Space Age -laajennuksen loppuvaiheen jatkuvasti tiedepaketteja kuluttaviin tutkimuksiin.',
            'Lisää tilaa ja prometiumtiedettä, jos saatavilla. Paras hyvin myöhään avaruuskauden tutkimusastioihin.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Käyttää kaikkia virallisia peruspelin ja Space Age -laajennuksen tiedepaketteja, jotka ovat nykyisessä modikokoonpanossa saatavilla.',
            'Käytä jokaista virallista perus- ja Space Age -tiedepakettia, joka on olemassa nykyisessä mod-sarjassa.',
        ),
    },
    'ro': {
        'mir-science-pack-ingredient-policy-space': (
            'Adaugă pachetele științifice spațiale când sunt disponibile. O modalitate simplă de a crește dificultatea după lansarea rachetei.',
            'Adăugați știința spațială atunci când este disponibilă. O simplă creștere a dificultății post-rachetă.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Adaugă pachetele științifice spațiale și cu prometiu când sunt disponibile. Recomandată pentru cercetările cu consum foarte mare de pachete din etapa finală a extensiei Space Age.',
            'Adăugați spațiu și știință prometiu atunci când sunt disponibile. Cel mai bun pentru chiuvetele de cercetare din Epoca Spațială foarte târzie.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Utilizează toate pachetele științifice oficiale din jocul de bază și extensia Space Age, disponibile în selecția actuală de moduri.',
            'Utilizați fiecare bază oficială și pachetul științific al Epocii Spațiale care există în setul de mod actual.',
        ),
    },
    'hu': {
        'mir-science-pack-ingredient-policy-space': (
            'Űrtudományos csomagokat ad hozzá, ha elérhetők. Egyszerű módja a rakétaindítás utáni nehézség növelésének.',
            'Adjon hozzá űrtudományt, ha elérhető. Egyszerű rakéta utáni nehézségi növekedés.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Űr- és prométiumtudományos csomagokat ad hozzá, ha elérhetők. A Space Age legkésőbbi, nagy csomagigényű kutatásaihoz ajánlott.',
            'Adjon hozzá helyet és prométiumtudományt, ha elérhető. A legkésőbbi űrkorszaki kutatási mosogatókhoz a legjobb.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Az alapjáték és a Space Age összes, a jelenlegi modkészletben elérhető hivatalos tudományos csomagját használja.',
            'Használjon minden hivatalos alap- és Space Age tudományos csomagot, amely az aktuális modkészletben található.',
        ),
    },
    'sk': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Pridá vesmírne a prométiové vedecké balíčky, ak sú dostupné. Vhodné pre náročný výskum v závere rozšírenia Space Age.',
            'Pridajte priestor a vedu prométia, ak je k dispozícii. Najlepšie pre veľmi neskoré výskumné výlevky vesmírneho veku.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Pridá vesmírne vedecké balíčky, ak sú dostupné. Jednoduché zvýšenie náročnosti po vypustení rakety.',
            'Pridajte vesmírnu vedu, ak je k dispozícii. Jednoduché zvýšenie obtiažnosti po rakete.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Použije všetky oficiálne vedecké balíčky základnej hry a rozšírenia Space Age, ktoré existujú v aktuálnej sade modov.',
            'Použite každú oficiálnu základňu a vedecký balík z Vesmírneho veku, ktorý existuje v aktuálnej sade modov.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Odstráni prekrývajúce sa bonusy MIR pre rakety a kanóny iba vtedy, keď povolená a dosiahnuteľná nekonečná technológia poskytuje presný náhradný účinok.',
            'Odstráňte prekrývajúce sa bonusy rakiet/kanónov MIR iba vtedy, keď povolená, dosiahnuteľná nekonečná technológia poskytuje presný efekt výmeny.',
        ),
    },
    'sl': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Doda vesoljske in prometijeve znanstvene pakete, ko so na voljo. Primerno za zahtevne raziskave ob koncu razširitve Space Age.',
            'Dodajte prostor in znanost o prometiju, ko je na voljo. Najboljše za raziskovalne ponore zelo pozne vesoljske dobe.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Doda vesoljske znanstvene pakete, ko so na voljo. Preprosto povečanje težavnosti po izstrelitvi rakete.',
            'Dodajte vesoljsko znanost, ko je na voljo. Preprosto povečanje težavnosti po raketi.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Uporabi vse uradne znanstvene pakete osnovne igre in razširitve Space Age, ki obstajajo v trenutnem naboru modov.',
            'Uporabite vsako uradno bazo in znanstveni paket Space Age, ki obstaja v trenutnem naboru modifikacije.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Odstrani prekrivajoče se bonuse MIR za rakete in topove samo, če omogočena in dosegljiva neskončna tehnologija zagotavlja enak nadomestni učinek.',
            'Odstranite MIR-jeve prekrivajoče se raketne/topove bonuse samo, ko omogočena, dosegljiva neskončna tehnologija zagotavlja natančen nadomestni učinek.',
        ),
    },
    'hr': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Dodaj svemirske i prometijske znanstvene pakete kad su dostupni. Prikladno za vrlo kasna istraživanja s velikom potrošnjom paketa u proširenju Space Age.',
            'Dodajte svemir i promethium znanost kada su dostupni. Najbolje za vrlo kasno svemirsko doba istraživačkih sudopera.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Dodaj svemirske znanstvene pakete kad su dostupni. Jednostavno povećanje težine nakon lansiranja rakete.',
            'Dodajte svemirsku znanost kada je dostupna. Jednostavno povećanje težine nakon raketiranja.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Koristi sve službene znanstvene pakete osnovne igre i proširenja Space Age koji postoje u trenutačnom skupu modova.',
            'Koristite sve službene baze i svemirsko doba znanstveni paket koji postoji u trenutnom modu.',
        ),
    },
    'sr': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Додај свемирске и прометијумске научне пакете када су доступни. Погодно за веома касна истраживања са великом потрошњом пакета у проширењу Space Age.',
            'Додајте простор и науку о прометијуму када су доступни. Најбоље за истраживачке судопере из веома касног свемирског доба.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Додај свемирске научне пакете када су доступни. Једноставно повећање тежине после лансирања ракете.',
            'Додајте свемирску науку када је доступна. Једноставно повећање тежине након ракетирања.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Користи све званичне научне пакете основне игре и проширења Space Age који постоје у тренутном скупу модова.',
            'Користите сваку званичну базу и научни пакет Спаце Аге који постоји у тренутном сету модова.',
        ),
    },
    'bg': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Добавя космически и прометиеви научни пакети, когато са достъпни. Най-подходящо за изследвания в много късния етап на Space Age, които постоянно консумират научни пакети.',
            'Добавете наука за пространство и прометий, когато е налично. Най-доброто за много късни изследователски мивки от космическата ера.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Добавя космически научни пакети, когато са достъпни. Прост начин да увеличите трудността след изстрелването на ракетата.',
            'Добавете космическа наука, когато е налична. Просто увеличение на трудността след ракета.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Използва всички официални научни пакети на основната игра и Space Age, налични в текущия набор от модове.',
            'Използвайте всяка официална база и научен пакет за космическата ера, който съществува в текущия набор от модове.',
        ),
    },
    'be': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Дадае касмічныя і праметыевыя навуковыя пакеты, калі яны даступныя. Найлепш для даследаванняў на вельмі познім этапе Space Age, якія бесперапынна спажываюць навуковыя пакеты.',
            'Дадайце прастору і праметый, калі яны даступныя. Лепш за ўсё падыходзіць для даследчых ракавін вельмі позняй касмічнай эры.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Дадае касмічныя навуковыя пакеты, калі яны даступныя. Просты спосаб павысіць складанасць пасля запуску ракеты.',
            'Дадайце касмічную навуку, калі ёсць. Простае павелічэнне складанасці пасля ракеты.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Выкарыстоўвае ўсе афіцыйныя навуковыя пакеты асноўнай гульні і Space Age, даступныя ў бягучым наборы модаў.',
            'Выкарыстоўвайце ўсе афіцыйныя базы і навуковыя пакеты касмічнай эпохі, якія існуюць у бягучым наборы модаў.',
        ),
    },
    'af': {
        'mir-science-pack-ingredient-policy-space': (
            'Voeg ruimtewetenskappakke by wanneer beskikbaar. ’n Eenvoudige manier om die moeilikheid ná vuurpyllansering te verhoog.',
            "Voeg ruimtewetenskap by wanneer beskikbaar. 'N Eenvoudige post-vuurpyl moeilikheid toename.",
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Voeg ruimte- en prometiumwetenskappakke by wanneer beskikbaar. Die beste vir baie laat Space Age-navorsing wat voortdurend wetenskappakke verbruik.',
            'Voeg spasie en promethiumwetenskap by wanneer beskikbaar. Beste vir baie laat ruimtetydperk-navorsingsputte.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Gebruik al die amptelike wetenskappakke van die basisspeletjie en Space Age wat in die huidige modkeuse beskikbaar is.',
            'Gebruik elke amptelike basis- en Space Age-wetenskappak wat in die huidige mod-stel bestaan.',
        ),
    },
    'ca': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Afegeix paquets científics espacials i de prometi quan estiguin disponibles. Indicat per a la recerca exigent de les etapes finals de Space Age.',
            "Afegeix ciència espacial i prometi quan estigui disponible. El millor per a embornals de recerca de l'Era Espacial molt tardana.",
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Afegeix paquets científics espacials quan estiguin disponibles. Un augment senzill de dificultat després del llançament del coet.',
            'Afegeix ciència espacial quan estigui disponible. Un simple augment de la dificultat després del coet.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Utilitza tots els paquets científics oficials del joc base i de Space Age presents al conjunt actual de mods.',
            "Utilitzeu totes les bases oficials i els paquets científics de l'Era Espacial que existeixin al conjunt de modificacions actual.",
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Elimina les bonificacions superposades de MIR per a coets i canons només si una tecnologia infinita habilitada i assolible proporciona l’efecte substitutiu exacte.',
            "Elimineu les bonificacions de coet/canó superposades de MIR només quan una tecnologia infinita activada i accessible proporcioni l'efecte de substitució exacte.",
        ),
    },
    'eo': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Aldonu spacajn kaj prometiajn sciencajn pakaĵojn kiam ili disponeblas. Taŭga por postulema esploro tre malfrue en Space Age.',
            'Aldonu spacon kaj prometion sciencon kiam disponeblas. Plej bone por tre malfruaj spac-epokaj esplorlavujoj.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Aldonu spacajn sciencajn pakaĵojn kiam ili disponeblas. Simpla plialtigo de malfacileco post raketlanĉo.',
            'Aldonu spacan sciencon kiam disponeblas. Simpla post-raketa malfacileco pliiĝo.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Uzu ĉiujn oficialajn sciencajn pakaĵojn de la baza ludo kaj de Space Age, kiuj ekzistas en la nuna modifaro.',
            'Uzu ĉiun oficialan bazon kaj sciencan pakaĵon de la Spaca Epoko kiu ekzistas en la nuna modifaro.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Forigu la interkovrantajn raketajn kaj kanonajn gratifikojn de MIR nur kiam ebligita, atingebla senfina teknologio provizas la precizan anstataŭan efikon.',
            'Forigu la interkovrajn raketojn/kanonajn gratifikojn de MIR nur kiam ebligita, atingebla senfina teknologio provizas la ĝustan anstataŭan efikon.',
        ),
    },
    'et': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Lisab kosmose- ja promeetiumiteaduspakid, kui need on saadaval. Sobib Space Age’i väga hiliste kulukate uuringute jaoks.',
            'Lisage ruumi ja prometiumiteadust, kui see on saadaval. Parim väga hilise kosmoseajastu uurimiseks mõeldud valamute jaoks.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Lisab kosmoseteaduspakid, kui need on saadaval. Lihtne raskuse suurendamine pärast raketi starti.',
            'Võimalusel lisage kosmoseteadus. Lihtne raketijärgne raskuste suurenemine.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Kasutab kõiki põhimängu ja Space Age’i ametlikke teaduspakke, mis on praeguses modifikatsioonide koosluses olemas.',
            'Kasutage kõiki praeguses modifikatsioonikomplektis olemasolevaid ametlikke baas- ja kosmoseajastu teaduspakette.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Eemaldab MIR-i kattuvad raketi- ja kahuriboonused ainult siis, kui lubatud ja saavutatav lõpmatu tehnoloogia annab täpse asendusmõju.',
            'Eemaldage MIR-i kattuvad raketi/kahuri boonused ainult siis, kui lubatud, ligipääsetav lõpmatu tehnoloogia tagab täpse asendusefekti.',
        ),
    },
    'fy-NL': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Foegje romte- en promethiumwittenskippakken ta as se beskikber binne. Geskikt foar kostber ûndersyk hiel let yn Space Age.',
            'Foegje romte en promethiumwittenskip ta as beskikber. Bêste foar heul lette Space Age-ûndersyksinks.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Foegje romtewittenskippakken ta as se beskikber binne. In ienfâldige ferheging fan de swierrichheid nei de raketlansearring.',
            'Foegje romtewittenskip ta as beskikber. In ienfâldige post-raket muoite tanimmen.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Brûkt alle offisjele wittenskippakken fan it basisspul en Space Age dy’t yn de hjoeddeiske modkombinaasje besteane.',
            "Brûk elk offisjele basis- en Space Age-wittenskippakket dat bestiet yn 'e hjoeddeistige mod-set.",
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Ferwideret oerlappende MIR-bonussen foar raketten en kanonnen allinnich as ynskeakele en berikbere ûneinige technology it krekte ferfangende effekt leveret.',
            'Ferwiderje de oerlappende raket-/kanonbonussen fan MIR allinich as in ynskeakele, berikbere ûneinige technology it krekte ferfangende effekt leveret.',
        ),
    },
    'is': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Bætir við geim- og prómetíumvísindapökkum ef þeir eru tiltækir. Hentar dýrum rannsóknum mjög seint í Space Age.',
            'Bættu við plássi og prómetíumvísindum þegar þau eru tiltæk. Best fyrir mjög seint geimaldarrannsóknir.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Bætir við geimvísindapökkum ef þeir eru tiltækir. Einföld aukning á erfiðleika eftir geimskot.',
            'Bættu við geimvísindum þegar þau eru tiltæk. Einföld erfiðleikaaukning eftir eldflaugar.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Notar alla opinbera vísindapakka grunnleiksins og Space Age sem eru til í núverandi viðbótasamsetningu.',
            'Notaðu alla opinbera grunn- og geimaldarvísindapakka sem eru til í núverandi mod setti.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Fjarlægir skarast eldflauga- og fallbyssubónusa MIR aðeins ef virk og aðgengileg óendanleg tækni veitir nákvæm staðgengilsáhrif.',
            'Fjarlægðu aðeins skarast eldflaugar/byssubónus MIR þegar virkjuð, aðgengileg óendanlega tækni veitir nákvæm skiptiáhrif.',
        ),
    },
    'ga-IE': {
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Cuir pacáistí eolaíochta spáis agus próiméitiam leis nuair atá siad ar fáil. Oiriúnach do thaighde dúshlánach sna céimeanna is déanaí de Space Age.',
            'Cuir spás agus eolaíocht promethium leis nuair atá sé ar fáil. Is fearr le haghaidh doirtil taighde Ré an Spáis an-déanach.',
        ),
        'mir-science-pack-ingredient-policy-space': (
            'Cuir pacáistí eolaíochta spáis leis nuair atá siad ar fáil. Méadú simplí deacrachta tar éis lainseáil roicéid.',
            'Cuir eolaíocht spáis leis nuair atá sé ar fáil. Méadú deacrachta iar-roicéad simplí.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Úsáid gach pacáiste eolaíochta oifigiúil ón mbunchluiche agus ó Space Age atá sa tacar mod reatha.',
            'Bain úsáid as gach bonn oifigiúil agus pacáiste eolaíochta Aois Spáis atá sa tacar mod reatha.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Bain bónais fhorluiteacha MIR do roicéid agus do ghunnaí móra ach amháin nuair a sholáthraíonn teicneolaíocht gan teorainn atá cumasaithe agus insroichte an éifeacht athsholáthair bheacht.',
            'Bain bónais roicéad/gunna forluiteacha MIR ach amháin nuair a sholáthraíonn teicneolaíocht chumasaithe insroichte gan teorainn an iarmhairt athsholáthair bheacht.',
        ),
    },
    'ar': {
        'mir-science-pack-ingredient-policy-space': (
            'إضافة حزم علوم الفضاء عند توفرها. طريقة بسيطة لزيادة الصعوبة بعد إطلاق الصاروخ.',
            'إضافة علوم الفضاء عند توفرها. زيادة صعوبة بسيطة بعد الصاروخ.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'إضافة حزم علوم الفضاء والبروميثيوم عند توفرها. مناسبة جدا لأبحاث Space Age المتأخرة التي تستهلك حزم العلوم باستمرار.',
            'أضف المساحة وعلم البروميثيوم عند توفرهما. الأفضل لأحواض أبحاث عصر الفضاء المتأخرة جدًا.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'استخدام جميع حزم العلوم الرسمية للعبة الأساسية وتوسعة Space Age المتاحة في مجموعة التعديلات الحالية.',
            'استخدم كل قاعدة رسمية وحزمة علوم عصر الفضاء الموجودة في مجموعة التعديل الحالية.',
        ),
    },
    'fa': {
        'mir-science-pack-ingredient-policy-space': (
            'در صورت دسترسی، بسته\u200cهای علمی فضایی را اضافه می\u200cکند. راه ساده\u200cای برای افزایش دشواری پس از پرتاب موشک است.',
            'در صورت وجود، علم فضایی را اضافه کنید. افزایش سختی ساده پس از موشک.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'در صورت دسترسی، بسته\u200cهای علمی فضایی و پرومتیوم را اضافه می\u200cکند. مناسب پژوهش\u200cهای بسیار دیرهنگام Space Age که پیوسته بسته\u200cهای علمی مصرف می\u200cکنند.',
            'در صورت وجود فضا و علم پرومتیم اضافه کنید. بهترین برای غرق\u200cهای تحقیقاتی بسیار دیرهنگام عصر فضا.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'از همه بسته\u200cهای علمی رسمی بازی پایه و Space Age که در مجموعه مدهای فعلی در دسترس\u200cاند استفاده می\u200cکند.',
            'از هر پایگاه رسمی و بسته علمی عصر فضا که در مجموعه مد فعلی وجود دارد استفاده کنید.',
        ),
    },
    'he': {
        'mir-science-pack-ingredient-policy-space': (
            'הוספת חבילות מדע חלל כאשר הן זמינות. דרך פשוטה להעלות את הקושי לאחר שיגור הרקטה.',
            'הוסף מדעי החלל כאשר זמין. עלייה פשוטה של \u200b\u200bקושי לאחר הרקטה.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'הוספת חבילות מדע חלל ופרומתיום כאשר הן זמינות. מתאים במיוחד למחקרים בשלבים מאוחרים מאוד של Space Age הצורכים חבילות מדע באופן מתמשך.',
            'הוסף שטח ומדע פרומתיום כאשר זמין. הטוב ביותר עבור שקעי מחקר מאוחרים מאוד של עידן החלל.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'שימוש בכל חבילות המדע הרשמיות של משחק הבסיס ושל Space Age הזמינות במערך המודים הנוכחי.',
            'השתמש בכל בסיס רשמי וחבילת מדע של עידן החלל שקיים בערכת המוד הנוכחית.',
        ),
    },
    'el': {
        'mir-science-pack-ingredient-policy-space': (
            'Προσθέτει διαστημικά επιστημονικά πακέτα όταν είναι διαθέσιμα. Ένας απλός τρόπος αύξησης της δυσκολίας μετά την εκτόξευση πυραύλου.',
            'Προσθέστε την επιστήμη του διαστήματος όταν είναι διαθέσιμη. Μια απλή αύξηση δυσκολίας μετά τον πύραυλο.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Προσθέτει διαστημικά επιστημονικά πακέτα και πακέτα προμεθίου όταν είναι διαθέσιμα. Κατάλληλο για πολύ προχωρημένες έρευνες του Space Age που καταναλώνουν συνεχώς επιστημονικά πακέτα.',
            'Προσθέστε space και επιστήμη προμεθίου όταν είναι διαθέσιμα. Το καλύτερο για πολύ όψιμους καταβόθρες έρευνας της Διαστημικής Εποχής.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Χρησιμοποιεί όλα τα επίσημα επιστημονικά πακέτα του βασικού παιχνιδιού και του Space Age που είναι διαθέσιμα στην τρέχουσα επιλογή mods.',
            'Χρησιμοποιήστε κάθε επίσημη βάση και επιστημονικό πακέτο Space Age που υπάρχει στο τρέχον σύνολο mod.',
        ),
    },
    'ka': {
        'mir-science-pack-ingredient-policy-space': (
            'ხელმისაწვდომობისას ამატებს კოსმოსურ სამეცნიერო პაკეტებს. სირთულის მარტივი გაზრდა რაკეტის გაშვების შემდეგ.',
            'დაამატეთ კოსმოსური მეცნიერება, როცა ხელმისაწვდომია. მარტივი პოსტ-რაკეტის სირთულის ზრდა.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'ხელმისაწვდომობისას ამატებს კოსმოსურ და პრომეთიუმის სამეცნიერო პაკეტებს. საუკეთესოა Space Age-ის გვიანდელი კვლევებისთვის, რომლებიც მუდმივად მოიხმარს სამეცნიერო პაკეტებს.',
            'დაამატეთ სივრცე და პრომეთიუმის მეცნიერება, როცა ხელმისაწვდომია. საუკეთესოა ძალიან გვიანი კოსმოსური ხანის კვლევის ნიჟარებისთვის.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'გამოიყენეთ ძირითადი თამაშისა და Space Age-ის ყველა ოფიციალური სამეცნიერო პაკეტი, რომელიც მოდების მიმდინარე ნაკრებში არსებობს.',
            'გამოიყენეთ ყველა ოფიციალური ბაზა და კოსმოსური ხანის სამეცნიერო პაკეტი, რომელიც არსებობს მიმდინარე მოდიფიკაციის კომპლექტში.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'MIR-ის რაკეტებისა და ქვემეხების გადაფარული ბონუსები მოიხსნება მხოლოდ მაშინ, როცა ჩართული და მიღწევადი უსასრულო ტექნოლოგია ზუსტ შემცვლელ ეფექტს უზრუნველყოფს.',
            'ამოიღეთ MIR-ის რაკეტის/ქვემეხის გადაფარვის ბონუსები მხოლოდ მაშინ, როდესაც ჩართული, ხელმისაწვდომი უსასრულო ტექნოლოგია უზრუნველყოფს ზუსტი ჩანაცვლების ეფექტს.',
        ),
    },
    'kk': {
        'mir-science-pack-ingredient-policy-space': (
            'Қолжетімді болғанда ғарыштық ғылым пакеттерін қосады. Зымыран ұшырылғаннан кейін қиындықты арттырудың қарапайым тәсілі.',
            'Қол жетімді болған кезде ғарыш туралы ғылымды қосыңыз. Зымыраннан кейінгі қарапайым қиындықты арттыру.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Қолжетімді болғанда ғарыштық және прометий ғылым пакеттерін қосады. Ғылым пакеттерін үнемі тұтынатын Space Age ойынының өте кеш зерттеулеріне лайық.',
            'Қол жетімді болған кезде ғарыш пен прометий ғылымын қосыңыз. Ғарыш дәуірінің өте кеш зерттеу раковиналары үшін ең жақсы.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Қазіргі модтар жинағындағы негізгі ойын мен Space Age-дің барлық ресми ғылым пакеттерін пайдаланады.',
            'Ағымдағы мод жинағында бар әрбір ресми базаны және Ғарыш дәуірі ғылыми жинағын пайдаланыңыз.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'MIR-дің қабаттасатын зымыран және зеңбірек бонустары қосылған әрі қолжетімді шексіз технология дәл алмастыру әсерін бергенде ғана алынады.',
            'Қосылған, қол жететін шексіз технология нақты ауыстыру әсерін қамтамасыз еткенде ғана MIR-дің қабаттасатын ракета/зеңбірек бонустарын алып тастаңыз.',
        ),
    },
    'sq': {
        'mir-science-pack-ingredient-policy-space': (
            'Shton paketa shkencore hapësinore kur janë të disponueshme. Një mënyrë e thjeshtë për të rritur vështirësinë pas lëshimit të raketës.',
            'Shto shkencën e hapësirës kur të jetë e mundur. Një rritje e thjeshtë e vështirësisë pas raketës.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Shton paketa shkencore hapësinore dhe të prometiumit kur janë të disponueshme. Më e përshtatshme për kërkimet shumë të vona të Space Age që konsumojnë vazhdimisht paketa shkencore.',
            'Shto hapësirë \u200b\u200bdhe shkencë promethium kur të jetë e mundur. Më e mira për mbytet kërkimore shumë të vonshme të Epokës Hapësinore.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Përdor të gjitha paketat shkencore zyrtare të lojës bazë dhe Space Age që janë të disponueshme në grupin aktual të modeve.',
            'Përdorni çdo bazë zyrtare dhe paketë shkencore të Epokës së Hapësirës që ekziston në grupin aktual të modalitetit.',
        ),
        'mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled': (
            'Hiq bonuset e mbivendosura të raketave dhe topave të MIR vetëm kur një teknologji e pafundme e aktivizuar dhe e arritshme ofron efektin e saktë zëvendësues.',
            'Hiqni bonuset e mbivendosura të raketës/topave të MIR vetëm kur një teknologji e pafundme e aktivizuar dhe e arritshme ofron efektin e saktë të zëvendësimit.',
        ),
    },
    'eu': {
        'mir-science-pack-ingredient-policy-space': (
            'Gehitu espazioko zientzia-paketeak eskuragarri daudenean. Kohetea jaurti ondoren zailtasuna handitzeko modu sinplea.',
            'Gehitu espazio-zientzia eskuragarri dagoenean. Kohetearen ondorengo zailtasuna handitzen da.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Gehitu espazioko eta prometiozko zientzia-paketeak eskuragarri daudenean. Space Age-ren oso beranduko ikerketetarako egokia, zientzia-paketeak etengabe kontsumitzeko.',
            'Gehitu espazioa eta prometio zientzia eskuragarri dagoenean. Espazio Aroaren oso beranduko ikerketa-hustuetarako onena.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Erabili oinarrizko jokoaren eta Space Age-ren zientzia-pakete ofizial guztiak, uneko mod multzoan eskuragarri daudenak.',
            'Erabili uneko mod multzoan dauden oinarri ofizial eta Espazio Aroko zientzia-pakete guztiak.',
        ),
    },
    'fil': {
        'mir-science-pack-ingredient-policy-space': (
            'Idagdag ang space science pack kapag magagamit. Simpleng paraan upang dagdagan ang hirap matapos maglunsad ng rocket.',
            'Magdagdag ng space science kapag available. Isang simpleng pagtaas ng kahirapan sa post-rocket.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Idagdag ang space at promethium science pack kapag magagamit. Pinakamainam para sa tuloy-tuloy na pagkonsumo ng science pack sa napakahuling pananaliksik sa Space Age.',
            'Magdagdag ng espasyo at promethium science kapag available. Pinakamahusay para sa napakahuli na paglubog ng pananaliksik sa Space Age.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Gamitin ang lahat ng opisyal na science pack mula sa base game at Space Age na magagamit sa kasalukuyang kombinasyon ng mod.',
            'Gamitin ang bawat opisyal na base at Space Age science pack na umiiral sa kasalukuyang set ng mod.',
        ),
    },
    'id': {
        'mir-science-pack-ingredient-policy-space': (
            'Menambahkan paket sains antariksa jika tersedia. Cara sederhana untuk meningkatkan kesulitan setelah peluncuran roket.',
            'Tambahkan ilmu luar angkasa bila tersedia. Peningkatan kesulitan pasca-roket yang sederhana.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Menambahkan paket sains antariksa dan prometium jika tersedia. Cocok untuk penelitian pada tahap akhir Space Age yang terus mengonsumsi paket sains.',
            'Tambahkan ilmu ruang dan promethium bila tersedia. Terbaik untuk penelitian Zaman Luar Angkasa yang sangat terlambat.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Menggunakan semua paket sains resmi dari gim dasar dan Space Age yang tersedia dalam pilihan mod saat ini.',
            'Gunakan setiap pangkalan resmi dan paket sains Space Age yang ada di set mod saat ini.',
        ),
    },
    'lt': {
        'mir-science-pack-ingredient-policy-space': (
            'Pridėti kosminių mokslo paketų, kai jie prieinami. Paprastas būdas padidinti sunkumą po raketos paleidimo.',
            'Kai įmanoma, pridėkite kosmoso mokslą. Paprastas sunkumo padidėjimas po raketos.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Pridėti kosminių ir prometio mokslo paketų, kai jie prieinami. Geriausiai tinka labai vėlyviems Space Age tyrimams, nuolat vartojantiems mokslo paketus.',
            'Jei įmanoma, pridėkite erdvės ir prometio mokslo. Geriausiai tinka labai vėlyvojo kosminio amžiaus tyrimų kriauklėms.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Naudoti visus oficialius bazinio žaidimo ir Space Age mokslo paketus, prieinamus dabartiniame modifikacijų rinkinyje.',
            'Naudokite kiekvieną oficialią bazę ir kosmoso amžiaus mokslo paketą, kuris yra dabartiniame modifikacijų rinkinyje.',
        ),
    },
    'lv': {
        'mir-science-pack-ingredient-policy-space': (
            'Pievienot kosmosa zinātnes pakotnes, kad tās pieejamas. Vienkāršs veids, kā palielināt grūtības pēc raķetes palaišanas.',
            'Pievienojiet kosmosa zinātni, ja iespējams. Vienkāršs grūtības pieaugums pēc raķetes.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Pievienot kosmosa un prometija zinātnes pakotnes, kad tās pieejamas. Vislabāk piemērots ļoti vēlai Space Age izpētei, kas nepārtraukti patērē zinātnes pakotnes.',
            'Pievienojiet kosmosa un prometija zinātni, kad tas ir pieejams. Vispiemērotākais ļoti vēlā kosmosa laikmeta izpētes izlietnēm.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Izmantot visas oficiālās pamata spēles un Space Age zinātnes pakotnes, kas pieejamas pašreizējā modu komplektā.',
            'Izmantojiet visas oficiālās bāzes un kosmosa laikmeta zinātnes pakotnes, kas pastāv pašreizējā moduļu komplektā.',
        ),
    },
    'th': {
        'mir-science-pack-ingredient-policy-space': (
            'เพิ่มชุดวิทยาศาสตร์อวกาศเมื่อมี เป็นวิธีง่าย ๆ ในการเพิ่มความยากหลังการปล่อยจรวด',
            'เพิ่มวิทยาศาสตร์อวกาศเมื่อมี ความยากหลังจรวดแบบธรรมดาเพิ่มขึ้น',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'เพิ่มชุดวิทยาศาสตร์อวกาศและโพรมีเทียมเมื่อมี เหมาะสำหรับการวิจัยช่วงท้ายมากของ Space Age ที่ใช้ชุดวิทยาศาสตร์อย่างต่อเนื่อง',
            'เพิ่มพื้นที่และวิทยาศาสตร์โพรมีเทียม หากมี ดีที่สุดสำหรับอ่างวิจัยยุคอวกาศตอนปลายมาก',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'ใช้ชุดวิทยาศาสตร์ทางการทั้งหมดจากเกมหลักและ Space Age ที่มีอยู่ในชุดม็อดปัจจุบัน',
            'ใช้ฐานอย่างเป็นทางการและแพ็ควิทยาศาสตร์ยุคอวกาศทั้งหมดที่มีอยู่ในชุดม็อดปัจจุบัน',
        ),
    },
    'vi': {
        'mir-science-pack-ingredient-policy-space': (
            'Thêm gói khoa học vũ trụ khi có thể. Đây là cách đơn giản để tăng độ khó sau khi phóng tên lửa.',
            'Thêm khoa học vũ trụ khi có sẵn. Tăng độ khó sau tên lửa đơn giản.',
        ),
        'mir-science-pack-ingredient-policy-space-and-promethium': (
            'Thêm gói khoa học vũ trụ và promethium khi có thể. Phù hợp nhất với nghiên cứu rất muộn của Space Age tiêu thụ gói khoa học liên tục.',
            'Thêm không gian và khoa học promethium khi có sẵn. Tốt nhất cho các nghiên cứu về Thời đại Không gian rất muộn.',
        ),
        'mir-science-pack-ingredient-policy-all-official': (
            'Sử dụng mọi gói khoa học chính thức của trò chơi cơ bản và Space Age có trong bộ mod hiện tại.',
            'Sử dụng mọi gói khoa học về Thời đại Không gian và Cơ sở chính thức tồn tại trong bộ mod hiện tại.',
        ),
    },
}
DIRECT_EFFECT_KEY = "technology-description.more-infinite-research.direct_effect"
REFERENCE_PATTERN = re.compile(
    r"(?P<section>technology-name|technology-description|modifier-description)\.more-infinite-research\.(?P<key>[a-z0-9_]+)"
)

# These are the finite active source references present in B6. The per-locale
# projected hashes below pin their historical values without making a local B6
# archive a CI dependency.
B6_RETAINED_KEYS = {
    'modifier-description': (
        'more-infinite-research.agricultural_growth_speed',
        'more-infinite-research.spoilage_preservation',
    ),
    'technology-description': (
        'more-infinite-research.agricultural_growth_speed',
        'more-infinite-research.cargo_bay_unloading_distance',
        'more-infinite-research.cargo_landing_pad_count',
        'more-infinite-research.direct_effect',
        'more-infinite-research.electric_shooting_speed',
        'more-infinite-research.flamethrower_shooting_speed',
        'more-infinite-research.lab_productivity',
        'more-infinite-research.recipe_productivity',
        'more-infinite-research.spoilage_preservation',
    ),
    'technology-name': (
        'more-infinite-research.research_advanced_circuit',
        'more-infinite-research.research_agricultural_growth_speed',
        'more-infinite-research.research_armor_components',
        'more-infinite-research.research_artificial_soil',
        'more-infinite-research.research_bacteria_cultivation',
        'more-infinite-research.research_batteries',
        'more-infinite-research.research_belts',
        'more-infinite-research.research_bioflux',
        'more-infinite-research.research_breeding',
        'more-infinite-research.research_bullets',
        'more-infinite-research.research_cannon_shooting_speed',
        'more-infinite-research.research_capture_robot_rockets',
        'more-infinite-research.research_carbon',
        'more-infinite-research.research_carbon_fiber',
        'more-infinite-research.research_cargo_bay_unloading_distance',
        'more-infinite-research.research_cargo_landing_pad_count',
        'more-infinite-research.research_character_crafting_speed',
        'more-infinite-research.research_character_mining_speed',
        'more-infinite-research.research_character_reach',
        'more-infinite-research.research_character_walking_speed',
        'more-infinite-research.research_concrete',
        'more-infinite-research.research_copper',
        'more-infinite-research.research_copper_cable',
        'more-infinite-research.research_electric_energy',
        'more-infinite-research.research_electric_engine',
        'more-infinite-research.research_electric_shooting_speed',
        'more-infinite-research.research_electronic_circuit',
        'more-infinite-research.research_engine',
        'more-infinite-research.research_explosives',
        'more-infinite-research.research_flamethrower_shooting_speed',
        'more-infinite-research.research_flying_robot_frame',
        'more-infinite-research.research_furnace',
        'more-infinite-research.research_gears',
        'more-infinite-research.research_grenades',
        'more-infinite-research.research_heavy_ammo',
        'more-infinite-research.research_holmium',
        'more-infinite-research.research_ice',
        'more-infinite-research.research_inserters',
        'more-infinite-research.research_inventory_capacity',
        'more-infinite-research.research_iron',
        'more-infinite-research.research_iron_sticks',
        'more-infinite-research.research_lab_productivity',
        'more-infinite-research.research_landfill',
        'more-infinite-research.research_lithium',
        'more-infinite-research.research_low_density_structure',
        'more-infinite-research.research_lubricant_productivity',
        'more-infinite-research.research_mining_drill',
        'more-infinite-research.research_modules',
        'more-infinite-research.research_molten_metals',
        'more-infinite-research.research_nutrients',
        'more-infinite-research.research_oil_cracking_productivity',
        'more-infinite-research.research_oil_processing_productivity',
        'more-infinite-research.research_plastic',
        'more-infinite-research.research_platform',
        'more-infinite-research.research_processing_unit',
        'more-infinite-research.research_quantum_processor',
        'more-infinite-research.research_rails',
        'more-infinite-research.research_robot_battery',
        'more-infinite-research.research_rocket_fuel',
        'more-infinite-research.research_rocket_shooting_speed',
        'more-infinite-research.research_rockets',
        'more-infinite-research.research_science_pack_productivity',
        'more-infinite-research.research_spoilage_preservation',
        'more-infinite-research.research_steel',
        'more-infinite-research.research_sulfur',
        'more-infinite-research.research_sulfuric_acid_productivity',
        'more-infinite-research.research_supercapacitor',
        'more-infinite-research.research_superconductor',
        'more-infinite-research.research_thruster_fuel_productivity',
        'more-infinite-research.research_thruster_oxidizer_productivity',
        'more-infinite-research.research_tungsten',
        'more-infinite-research.research_walls',
    ),
}

# The current laboratory wording intentionally superseded the older B6 wording;
# keep it rather than overwriting an existing translation during restoration.
CURRENT_TRANSLATION_OVERRIDES = {
    'de': {
        'technology-name.more-infinite-research.research_lab_productivity': 'Laborproduktivität',
    },
    'en': {
        'technology-name.more-infinite-research.research_lab_productivity': 'Laboratory productivity',
    },
}

# Accepted meaning corrections retain each reviewed current literal before normalizing
# only that value to its historical B6 literal; the complete historical projection stays pinned.
# The Russian corrections below originate in AstardGrimoire/more-infinite-research
# commit 389a8b848145a89713be32b658c80113565246b4, locale/ru/more-infinite-research.cfg.
# Direct-effect #1768 uses the raw source/locale/<language>/more-infinite-research.cfg
# blobs from published v5.0.10 commit 958e34dd2701418c71f74ae094c26ff7cd467e6b:
# each pair preserves that translation's original first benefit sentence and restores
# only the removed active-lab-science suffix while normalizing the B6 projection.
ACCEPTED_POST_B6_CORRECTIONS = {
    'ru': {
        # Current authored manufacturing and plate identities, retaining exact B6 values.
        'technology-name.more-infinite-research.research_mining_drill': (
            'Продуктивность производства буров', 'Продуктивность буров',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Продуктивность стальных плит', 'Продуктивность стальных балок',
        ),
        'technology-name.more-infinite-research.research_heavy_ammo': (
            'Продуктивность пушечных снарядов', 'Производительность артиллерийского снаряда',
        ),
        'technology-name.more-infinite-research.research_thruster_fuel_productivity': (
            'Продуктивность топлива для ускорителя', 'Расход топлива двигателя',
        ),
        'technology-name.more-infinite-research.research_thruster_oxidizer_productivity': (
            'Продуктивность окислителя для ускорителя', 'Производительность двигателя окислителя',
        ),
        # Additional contributor wording independently reconciled in CONT-16
        # (semantic review 3E5BB8AC). Preserve the original B6 projection below.
        'technology-name.more-infinite-research.research_agricultural_growth_speed': (
            'Скорость роста растений', 'Скорость роста сельского хозяйства',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Продуктивность лабораторий', 'Продуктивность исследований',
        ),
        'technology-name.more-infinite-research.research_lubricant_productivity': (
            'Продуктивность смазочной жидкости', 'Производительность смазки',
        ),
        'technology-name.more-infinite-research.research_oil_cracking_productivity': (
            'Продуктивность крекинга нефтепродуктов', 'Производительность крекинга нефти',
        ),
        'technology-name.more-infinite-research.research_oil_processing_productivity': (
            'Продуктивность переработки нефти', 'Производительность нефтепереработки',
        ),
        'technology-name.more-infinite-research.research_sulfuric_acid_productivity': (
            'Продуктивность серной кислоты', 'Производительность серной кислоты',
        ),
        'technology-description.more-infinite-research.spoilage_preservation': (
            'Увеличивает глобальный модификатор времени порчи посредством ограниченного скриптового эффекта. '
            'Существующие портящиеся предметы могут сохранять текущие сроки порчи до проверки в игре.',
            'Увеличивает глобальный модификатор времени порчи посредством ограниченного скриптового эффекта. '
            'Существующие портимые предметы могут сохранять текущие сроки порчи до тех пор, пока не будут проверены в игре.',
        ),
        'technology-description.more-infinite-research.agricultural_growth_speed': (
            'Сокращает оставшееся время роста недавно посаженных сельскохозяйственными башнями растений '
            'посредством ограниченного скриптового эффекта.',
            'Сокращает оставшееся время роста недавно посаженных сельскохозяйственных башенных растений '
            'за счет ограниченного скриптового эффекта.',
        ),
        'technology-description.more-infinite-research.electric_shooting_speed': (
            'Увеличивает скорость стрельбы электрического оружия. В базовой игре это влияет на электроразрядную защиту; '
            'со Space Age это также влияет на оружие Теслы, если доступна категория боеприпасов Теслы.',
            'Увеличивает скорость стрельбы из электрического оружия. В ванили это влияет на защиту от разряда; '
            'в Space Age это также влияет на оружие Tesla, если доступна категория боеприпасов Tesla.',
        ),
        'modifier-description.more-infinite-research.agricultural_growth_speed': (
            'Скорость роста растений: +__1__% за уровень.',
            'Скорость роста сельского хозяйства: +__1__% за уровень.',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Добавляет бесконечно повторяемый бонус.", "Добавляет бесконечно повторяемый бонус. Исследовательские пакеты выбираются из активных лабораторий, чтобы технология оставалась исследуемой с совместимыми наборами модов.",
        ),
    },
    'af': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktiwiteit van mynboorvervaardiging', 'Mynboorproduktiwiteit',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratoriumproduktiwiteit', 'Navorsingsproduktiwiteit',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Staalplaatproduktiwiteit', 'Staalproduktiwiteit',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Voeg 'n oneindige herhaalbare bonus by.", "Voeg 'n oneindige herhaalbare bonus by. Wetenskappakkette word uit aktiewe laboratoriums gekies, sodat die tegnologie navorsbaar bly met versoenbare mod-stelle.",
        ),
    },
    'ar': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'إنتاجية تصنيع آلات التعدين', 'إنتاجية حفر التعدين',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'إنتاجية المختبرات', 'إنتاجية البحث',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "يضيف مكافأة لا حصر لها قابلة للتكرار.", "يضيف مكافأة لا حصر لها قابلة للتكرار. يتم اختيار حزم العلوم من المعامل النشطة بحيث تظل التكنولوجيا قابلة للبحث باستخدام مجموعات التعديل المتوافقة.",
        ),
    },
    'be': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Прадукцыйнасць вытворчасці горных свідраў', 'Прадукцыйнасць горнага свідра',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Прадукцыйнасць лабараторый', 'Прадукцыйнасць даследаванняў',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Прадукцыйнасць сталёвых пліт', 'Прадукцыйнасць сталёвых балак',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Дадае бясконцы паўторны бонус.", "Дадае бясконцы паўторны бонус. Навуковыя пакеты выбіраюцца з дзеючых лабараторый, таму тэхналогія застаецца даступнай для даследавання з дапамогай сумяшчальных набораў модаў.",
        ),
    },
    'bg': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Производителност при производството на минни бормашини', 'Производителност на минна бормашина',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Производителност на лабораториите', 'Продуктивност на изследванията',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Производителност на стоманените плочи', 'Производителност на стомана',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Добавя безкраен повторяем бонус.", "Добавя безкраен повторяем бонус. Научните пакети се избират от активни лаборатории, така че технологията остава изследваема със съвместими комплекти модове.",
        ),
    },
    'ca': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Productivitat de la fabricació de perforadores mineres', 'Productivitat de la perforació minera',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Productivitat dels laboratoris', 'Productivitat de la recerca',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Afegeix una bonificació repetible infinita.", "Afegeix una bonificació repetible infinita. Els paquets de ciència es seleccionen dels laboratoris actius, de manera que la tecnologia segueix sent investigable amb conjunts de modificacions compatibles.",
        ),
    },
    'cs': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivita výroby těžebních vrtáků', 'Produktivita těžebních vrtáků',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Přidá nekonečný opakovatelný bonus.", "Přidá nekonečný opakovatelný bonus. Vědecké balíčky jsou vybírány z aktivních laboratoří, takže technologii lze zkoumat pomocí kompatibilních sad modů.",
        ),
    },
    'da': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivitet ved fremstilling af minebor', 'Produktivitet til minedrift',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratorieproduktivitet', 'Forskningsproduktivitet',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Tilføjer en uendelig gentagelig bonus.", "Tilføjer en uendelig gentagelig bonus. Science packs er udvalgt fra aktive laboratorier, så teknologien forbliver researchbar med kompatible modsæt.",
        ),
    },
    'de': {
        # R07 visual review: use the native 2.1.23 Space Age item/recipe noun
        # "Rakete fuer Gefangennahme" while retaining the original B6 literal.
        'technology-name.more-infinite-research.research_capture_robot_rockets': (
            'Produktivität von Raketen für Gefangennahme',
            'Erfassen Sie die Produktivität von Bot-Raketen',
        ),
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivität bei der Herstellung von Erzförderern',
            'Erzförderer-Produktivität',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Fügt einen unendlich wiederholbaren Bonus hinzu.", "Fügt einen unendlich wiederholbaren Bonus hinzu. Wissenschaftspakete werden aus aktiven Laboren ausgewählt, damit die Technologie mit kompatiblen Mod-Sätzen erforschbar bleibt.",
        ),
    },
    'el': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Παραγωγικότητα κατασκευής τρυπανιών εξόρυξης', 'Παραγωγικότητα τρυπανιού εξόρυξης',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Παραγωγικότητα εργαστηρίων', 'Ερευνητική παραγωγικότητα',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Παραγωγικότητα χαλύβδινων πλακών', 'Παραγωγικότητα βέργας ατσαλιού',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Προσθέτει ένα άπειρο επαναλαμβανόμενο μπόνους.", "Προσθέτει ένα άπειρο επαναλαμβανόμενο μπόνους. Τα επιστημονικά πακέτα επιλέγονται από ενεργά εργαστήρια, ώστε η τεχνολογία να παραμένει ερευνήσιμη με συμβατά σετ mod.",
        ),
    },
    'en': {
        'technology-description.more-infinite-research.direct_effect': (
            "Adds an infinite repeatable bonus.", "Adds an infinite repeatable bonus. Science packs are selected from active labs so the technology remains researchable with compatible mod sets.",
        ),
    },
    'eo': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktiveco de fabrikado de minboriloj', 'Minindustria borilo produktiveco',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktiveco de laboratorioj', 'Esploru produktivecon',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Aldonas senfinan ripeteblan gratifikon.", "Aldonas senfinan ripeteblan gratifikon. Sciencaj pakoj estas elektitaj el aktivaj laboratorioj, do la teknologio restas esplorebla kun kongruaj mod-aroj.",
        ),
    },
    'es-ES': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Productividad en la fabricación de perforadoras', 'Productividad de perforadoras',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Añade una bonificación infinita repetible.", "Añade una bonificación infinita repetible. Los paquetes de ciencia se seleccionan a partir de los laboratorios activos para que la tecnología siga siendo investigable con conjuntos de mods compatibles.",
        ),
    },
    'et': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Kaevanduspuuride tootmise produktiivsus', 'Kaevanduspuurimise tootlikkus',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laborite produktiivsus', 'Uurimise produktiivsus',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Lisab lõputu korratava boonuse.", "Lisab lõputu korratava boonuse. Teaduspaketid valitakse aktiivsetest laboritest, nii et tehnoloogia on ühilduvate modikomplektidega uuritav.",
        ),
    },
    'eu': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Meatze-zulagailuak fabrikatzearen produktibitatea', 'Meatze-zulagailuen produktibitatea',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laborategien produktibitatea', 'Ikertu produktibitatea',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Altzairuzko plaken produktibitatea', 'Altzairuaren produktibitatea',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Hobari errepikagarri infinitua gehitzen du.", "Hobari errepikagarri infinitua gehitzen du. Zientzia-paketeak laborategi aktiboetatik hautatzen dira, teknologiak mod-multzo bateragarriekin ikertu ahal izateko.",
        ),
    },
    'fa': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'بهره\u200cوری ساخت دستگاه حفاری معدن', 'بهره وری مته معدن',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'بهره\u200cوری آزمایشگاه', 'بهره وری تحقیق',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "یک جایزه قابل تکرار بی نهایت اضافه می کند.", "یک جایزه قابل تکرار بی نهایت اضافه می کند. بسته‌های علمی از آزمایشگاه‌های فعال انتخاب می‌شوند، بنابراین فناوری با مجموعه‌های مد سازگار قابل تحقیق باقی می‌ماند.",
        ),
    },
    'fi': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Kaivosporien valmistuksen tuottavuus', 'Kaivosporan tuottavuus',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratorioiden tuottavuus', 'Tutkimuksen tuottavuus',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Lisää loputtoman toistettavan bonuksen.", "Lisää loputtoman toistettavan bonuksen. Tiedepaketit valitaan aktiivisista laboratorioista, joten tekniikka pysyy tutkittavissa yhteensopivien mod-sarjojen kanssa.",
        ),
    },
    'fil': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktibidad ng paggawa ng mining drill', 'Produktibidad ng drill sa pagmimina',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktibidad ng laboratoryo', 'Produktibidad ng pananaliksik',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Produktibidad ng platong bakal', 'Produktibidad ng bakal',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Nagdaragdag ng walang katapusang nauulit na bonus.", "Nagdaragdag ng walang katapusang nauulit na bonus. Pinipili ang mga science pack mula sa mga aktibong lab upang manatiling masasaliksik ang teknolohiya sa mga katugmang mod set.",
        ),
    },
    'fr': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Productivité de fabrication des foreuses minières', 'Productivité des foreuses minières',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Ajoute un bonus répétable à l'infini.", "Ajoute un bonus répétable à l'infini. Les packs de science sont choisis à partir des laboratoires actifs afin que la technologie reste recherchable avec les ensembles de mods compatibles.",
        ),
    },
    'fy-NL': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktiviteit fan it meitsjen fan mynbouboarren', 'Produktiviteit fan mynbouboarnen',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratoariumproduktiviteit', 'Undersyksproduktiviteit',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Foeget in ûneinige werhelle bonus ta.", "Foeget in ûneinige werhelle bonus ta. Wittenskipspakketten wurde selektearre út aktive laboratoaren, sadat de technology ûndersiikber bliuwt mei kompatibele mod-sets.",
        ),
    },
    'ga-IE': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Táirgiúlacht mhonarú druileanna mianadóireachta', 'Táirgiúlacht druileála mianadóireachta',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Táirgiúlacht saotharlann', 'Déan taighde ar tháirgiúlacht',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Cuirtear bónas in-athdhéanta gan teorainn leis.", "Cuirtear bónas in-athdhéanta gan teorainn leis. Roghnaítear pacáistí eolaíochta ó shaotharlanna gníomhacha agus mar sin is féidir taighde a dhéanamh ar an teicneolaíocht le tacair modúil comhoiriúnacha.",
        ),
    },
    'he': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'פרודוקטיביות ייצור מקדחי כרייה', 'פרודוקטיביות של מקדחי כרייה',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'פרודוקטיביות מעבדות', 'פרודוקטיביות מחקר',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "מוסיף בונוס אינסופי שניתן לחזור עליו.", "מוסיף בונוס אינסופי שניתן לחזור עליו. ערכות מדע נבחרות ממעבדות פעילות כך שהטכנולוגיה נשארת ניתנת למחקר עם ערכות מוד תואמות.",
        ),
    },
    'hr': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivnost proizvodnje rudarskih bušilica', 'Produktivnost rudarske bušilice',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktivnost laboratorija', 'Istraživačka produktivnost',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Dodaje beskonačni ponovljivi bonus.", "Dodaje beskonačni ponovljivi bonus. Znanstveni paketi biraju se iz aktivnih laboratorija tako da se tehnologija može istražiti s kompatibilnim setovima modifikacija.",
        ),
    },
    'hu': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Bányafúrók gyártásának termelékenysége', 'Bányászati fúró termelékenység',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratóriumi termelékenység', 'Kutatási termelékenység',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Végtelen megismételhető bónuszt ad hozzá.", "Végtelen megismételhető bónuszt ad hozzá. A tudományos csomagokat az aktív laborokból választják ki, így a technológia kutatható marad a kompatibilis modkészletekkel.",
        ),
    },
    'id': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivitas pembuatan bor pertambangan', 'Produktivitas bor pertambangan',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktivitas laboratorium', 'Produktivitas penelitian',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Menambahkan bonus berulang yang tak terbatas.", "Menambahkan bonus berulang yang tak terbatas. Paket sains dipilih dari laboratorium aktif sehingga teknologinya tetap dapat diteliti dengan set mod yang kompatibel.",
        ),
    },
    'is': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Framleiðni við smíði námbora', 'Framleiðni námubora',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Framleiðni rannsóknarstofa', 'Rannsaka framleiðni',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Bætir við óendanlega endurteknum bónus.", "Bætir við óendanlega endurteknum bónus. Vísindapakkar eru valdir úr virkum rannsóknarstofum þannig að tæknin er áfram rannsóknarhæf með samhæfum mod settum.",
        ),
    },
    'it': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produttività di fabbricazione delle trivelle minerarie', 'Produttività delle trivelle minerarie',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Aggiunge un bonus ripetibile all'infinito.", "Aggiunge un bonus ripetibile all'infinito. I pacchetti scientifici vengono scelti dai laboratori attivi, così la tecnologia rimane ricercabile con set di mod compatibili.",
        ),
    },
    'ja': {
        'technology-name.more-infinite-research.research_mining_drill': (
            '掘削機製造の生産性', 'マイニングドリルの生産性',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "無限に繰り返し可能なボーナスを追加します。", "無限に繰り返し可能なボーナスを追加します。サイエンス パックはアクティブなラボから選択されるため、テクノロジーは互換性のある MOD セットで引き続き研究可能です。",
        ),
    },
    'ka': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'სამთო საბურღების წარმოების პროდუქტიულობა', 'სამთო საბურღი პროდუქტიულობა',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'ლაბორატორიის პროდუქტიულობა', 'კვლევის პროდუქტიულობა',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'ფოლადის ფირფიტების პროდუქტიულობა', 'ფოლადის პროდუქტიულობა',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "ამატებს უსასრულო განმეორებად ბონუსს.", "ამატებს უსასრულო განმეორებად ბონუსს. სამეცნიერო პაკეტები შერჩეულია აქტიური ლაბორატორიებიდან, ასე რომ, ტექნოლოგია რჩება შესასწავლად თავსებადი მოდების კომპლექტებით.",
        ),
    },
    'kk': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Кен бұрғыларын өндіру өнімділігі', 'Тау-кен бұрғысының өнімділігі',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Зертхана өнімділігі', 'Зерттеу өнімділігі',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Болат тақталардың өнімділігі', 'Болат өнімділігі',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Шексіз қайталанатын бонус қосады.", "Шексіз қайталанатын бонус қосады. Ғылыми жинақтар белсенді зертханалардан таңдалады, сондықтан технология үйлесімді мод жиынтықтарымен зерттелетін болып қалады.",
        ),
    },
    'ko': {
        'technology-name.more-infinite-research.research_mining_drill': (
            '채굴 드릴 제조 생산성', '채굴 드릴 생산성',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "무한 반복 보너스를 추가합니다.", "무한 반복 보너스를 추가합니다. 과학 팩은 활성 실험실에서 선택되므로 해당 기술은 호환 가능한 모드 세트로 계속 연구할 수 있습니다.",
        ),
    },
    'lt': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Kasybos gręžtuvų gamybos produktyvumas', 'Kasybos gręžimo našumas',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratorijų produktyvumas', 'Tyrimo produktyvumas',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Plieno plokščių produktyvumas', 'Plieninės sijos produktyvumas',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Prideda begalinę pakartojamą premiją.", "Prideda begalinę pakartojamą premiją. Mokslo paketai parenkami iš aktyvių laboratorijų, todėl technologiją galima ištirti naudojant suderinamus modifikacijų rinkinius.",
        ),
    },
    'lv': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Ieguves urbju ražošanas produktivitāte', 'Kalnrūpniecības urbju produktivitāte',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratoriju produktivitāte', 'Pētniecības produktivitāte',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Tērauda plākšņu produktivitāte', 'Tērauda stieņu produktivitāte',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Pievieno bezgalīgu atkārtojamu bonusu.", "Pievieno bezgalīgu atkārtojamu bonusu. Zinātnes pakotnes ir atlasītas no aktīvām laboratorijām, tāpēc tehnoloģija joprojām ir pētāma ar saderīgiem moduļu komplektiem.",
        ),
    },
    'nl': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Productiviteit bij de productie van mijnbouwboren', 'Productiviteit van mijnbouwboren',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Voegt een oneindig herhaalbare bonus toe.", "Voegt een oneindig herhaalbare bonus toe. Wetenschapspakketten worden geselecteerd uit actieve laboratoria, zodat de technologie onderzoekbaar blijft met compatibele mod-sets.",
        ),
    },
    'no': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivitet ved produksjon av gruvebor', 'Produktivitet for gruvebor',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratorieproduktivitet', 'Forskningsproduktivitet',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Stålplateproduktivitet', 'Stålproduktivitet',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Legger til en uendelig repeterbar bonus.", "Legger til en uendelig repeterbar bonus. Vitenskapspakker er valgt fra aktive laboratorier, slik at teknologien forblir forskningbar med kompatible mod-sett.",
        ),
    },
    'pl': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktywność produkcji wiertnic górniczych', 'Produktywność wiertnic górniczych',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Dodaje nieskończenie powtarzalną premię.", "Dodaje nieskończenie powtarzalną premię. Pakiety naukowe są wybierane z aktywnych laboratoriów, aby technologia pozostała możliwa do zbadania z kompatybilnymi zestawami modów.",
        ),
    },
    'pt-BR': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produtividade da fabricação de mineradoras', 'Produtividade de mineradoras',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Adiciona um bônus infinito repetível.", "Adiciona um bônus infinito repetível. Os pacotes científicos são selecionados a partir dos laboratórios ativos para que a tecnologia continue pesquisável com conjuntos de mods compatíveis.",
        ),
    },
    'pt-PT': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produtividade do fabrico de perfuradoras mineiras', 'Produtividade da perfuração de mineração',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produtividade dos laboratórios', 'Produtividade em pesquisa',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Produtividade de placas de aço', 'Produtividade do aço',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Adiciona um bônus repetível infinito.", "Adiciona um bônus repetível infinito. Os pacotes científicos são selecionados em laboratórios ativos para que a tecnologia permaneça pesquisável com conjuntos de mods compatíveis.",
        ),
    },
    'ro': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Productivitatea fabricării instalațiilor de minerit', 'Productivitatea forajului minier',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Productivitatea laboratorului', 'Cercetare productivitate',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Adaugă un bonus repetabil infinit.", "Adaugă un bonus repetabil infinit. Pachetele științifice sunt selectate din laboratoarele active, astfel încât tehnologia rămâne cercetabilă cu seturi de mod compatibile.",
        ),
    },
    'sk': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivita výroby ťažobných vrtákov', 'Produktivita banských vrtákov',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktivita laboratórií', 'Produktivita výskumu',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Pridáva nekonečný opakovateľný bonus.", "Pridáva nekonečný opakovateľný bonus. Vedecké balíčky sa vyberajú z aktívnych laboratórií, takže technológia zostáva skúmateľná pomocou kompatibilných súprav modov.",
        ),
    },
    'sl': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivnost izdelave rudarskih vrtalnikov', 'Produktivnost rudarskega vrtanja',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktivnost laboratorijev', 'Raziskovalna produktivnost',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Doda neskončen ponovljiv bonus.", "Doda neskončen ponovljiv bonus. Znanstveni paketi so izbrani iz aktivnih laboratorijev, tako da je tehnologija še vedno raziskljiva z združljivimi sklopi modov.",
        ),
    },
    'sq': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktiviteti i prodhimit të shpuesve minerarë', 'Produktiviteti i shpimit të minierave',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Produktiviteti i laboratorëve', 'Produktiviteti i kërkimit',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Produktiviteti i pllakave të çelikut', 'Produktiviteti i çelikut',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Shton një bonus të pafund të përsëritshëm.", "Shton një bonus të pafund të përsëritshëm. Paketat shkencore zgjidhen nga laboratorë aktivë, në mënyrë që teknologjia të mbetet e kërkueshme me grupe modash të përputhshme.",
        ),
    },
    'sr': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Продуктивност производње рударских бушилица', 'Продуктивност рударских бушилица',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Продуктивност лабораторије', 'Продуктивност истраживања',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Додаје бесконачан поновљив бонус.", "Додаје бесконачан поновљив бонус. Научни пакети се бирају из активних лабораторија, тако да се технологија може истражити са компатибилним сетовима модова.",
        ),
    },
    'sv-SE': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Produktivitet vid tillverkning av gruvborrar', 'Produktivitet för gruvborr',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Lägger till en oändlig upprepningsbar bonus.", "Lägger till en oändlig upprepningsbar bonus. Vetenskapspaket väljs från aktiva laboratorier så att tekniken förblir forskningsbar med kompatibla mod-set.",
        ),
    },
    'th': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'ผลิตภาพการผลิตเครื่องขุด', 'ประสิทธิภาพการขุดเจาะ',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'ผลิตภาพห้องทดลอง', 'ประสิทธิภาพการวิจัย',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'ผลิตภาพแผ่นเหล็กกล้า', 'วิทยาการผลผลิตแผ่นเหล็กกล้า',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "เพิ่มโบนัสที่ทำซ้ำได้ไม่สิ้นสุด", "เพิ่มโบนัสที่ทำซ้ำได้ไม่สิ้นสุด ชุดวิทยาศาสตร์ได้รับการคัดเลือกจากห้องปฏิบัติการที่ใช้งานอยู่ ดังนั้นเทคโนโลยีจึงสามารถวิจัยได้ด้วยชุดม็อดที่เข้ากันได้",
        ),
    },
    'tr': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Maden sondajı imalat verimliliği', 'Madencilik sondaj verimliliği',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Laboratuvar verimliliği', 'Araştırma verimliliği',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Sonsuz tekrarlanabilir bonus ekler.", "Sonsuz tekrarlanabilir bonus ekler. Bilim paketleri aktif laboratuvarlardan seçilir, böylece teknoloji uyumlu mod setleriyle araştırılabilir kalır.",
        ),
    },
    'uk': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Продуктивність виробництва гірничих бурів', 'Продуктивність гірничого бура',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Продуктивність сталевих плит', 'Продуктивність сталевих балок',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Продуктивність лабораторій', 'Продуктивність досліджень',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Додає нескінченний повторюваний бонус.", "Додає нескінченний повторюваний бонус. Наукові пакети вибираються з активних лабораторій, тому технологію можна досліджувати за допомогою сумісних наборів модів.",
        ),
    },
    'vi': {
        'technology-name.more-infinite-research.research_mining_drill': (
            'Năng suất chế tạo máy khoan', 'Năng suất khoan khai thác',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            'Năng suất phòng thí nghiệm', 'Năng suất nghiên cứu',
        ),
        'technology-name.more-infinite-research.research_steel': (
            'Năng suất tấm thép', 'Năng suất thép',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "Thêm phần thưởng có thể lặp lại vô hạn.", "Thêm phần thưởng có thể lặp lại vô hạn. Các gói khoa học được chọn từ các phòng thí nghiệm đang hoạt động nên công nghệ vẫn có thể nghiên cứu được với các bộ mod tương thích.",
        ),
    },
    'zh-CN': {
        'technology-name.more-infinite-research.research_mining_drill': (
            '采矿机制造产能', '采矿机产能',
        ),
        'technology-name.more-infinite-research.research_thruster_fuel_productivity': (
            '推进器燃料产能', '推进器燃油效率',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            '研究中心研究产能', '研究生产力',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "添加无限可重复的奖励。", "添加无限可重复的奖励。科学包是从活跃的实验室中选择的，因此该技术仍然可以通过兼容的模组集进行研究。",
        ),
    },
    'zh-TW': {
        'technology-name.more-infinite-research.research_mining_drill': (
            '採礦鑽機製造生產力', '採礦鑽機生產率',
        ),
        'technology-name.more-infinite-research.research_thruster_fuel_productivity': (
            '推進器燃料生產力', '推進器燃油效率',
        ),
        'technology-name.more-infinite-research.research_lab_productivity': (
            '研究中心研究生產力', '研究生產力',
        ),
        'technology-description.more-infinite-research.direct_effect': (
            "添加無限可重複的獎勵。", "添加無限可重複的獎勵。科學包是從活躍的實驗室中選擇的，因此該技術仍然可以透過相容的模組集進行研究。",
        ),
    },
}

EXPECTED_RETAINED_PROJECTION_SHA256 = {
    'af': 'CB8F1EEEEBA24911BAC1E2B4A909C6698736BE14F50734D57EB86E86BD4F3817',
    'ar': '09F2DD177C5A1F1660E7456B895B01723E0ED93F1B924D7539CDCD492CAFDCDE',
    'be': '7B90B6A5B398078C0D129C61A80F4592065A74CEB70D23A0D58AC4186635ACD9',
    'bg': 'ACF1BD6CD53BADEA0C846D95A34E8E362F93B8F17290AE151EE8BE5EE3428667',
    'ca': '8518017BBC531975B95EC2E51A51C24CDBFB708FF7FC08F46176DF93AB76EE36',
    'cs': 'F1AC9E1D846B019FEB48250265F47E119C59CE83927B681F27BBAC9BB71DF748',
    'da': '2311136C0A32F7B634883B1C64E270C2B0CFE02763D210C6EB5CA13F3966B34F',
    'de': '7D20D8F6B0F5F3940F281B00166991DEFB6FB11B2B9EC5756E175FE008B53745',
    'el': 'A55E1BDA8B3ADBB87A8FC1FDB5BADB388F257FAD9AB878F4898D6663FD85A3D3',
    'en': 'A603DADA9F23D75D5F33856440A9EDDA4F130936ACE5FCEFD37C8E58BE1BD5E9',
    'eo': '71921D7C3E3BA33AC66C9D210D2DED284D63FE27F045120E48A62D1E8C5C2E15',
    'es-ES': '90CF7F1A69A6B8752FCFC941DE4D03B0DA64912BE46A8718AF1BAFF414544414',
    'et': '06EAEAB3503214555D78DF2DC605D00C5DE4448E49214DFC98E4DC79D542486F',
    'eu': 'C8882CB42E037001CDFB32F05FE12A4FAEC2EF76F5794FB8E814D33BD9956B67',
    'fa': '2A63E43A51C4E8A69080CF3EC4EDF358EDA123856342241D62BB81979C60B9F2',
    'fi': '9CC78CD89DF4EC1144F7E918C5880EF8E62EA1EC5FCF5FF3309703B6371DF204',
    'fil': '8CBCF20F5AA737D1CEF561095F7A11BE6C74EF1EB423F8FCABC0B2ED35474A62',
    'fr': '9DAEF3458BC060FB69412F0672244543BCDB987D6F8EA6B6761DAB68A56B9D50',
    'fy-NL': '1605F30FA7620E67D67D813A88A44C6C8AD5613C8E6AA7AC0D4860E56A4E0BE7',
    'ga-IE': 'C92FF4B81D54BB28074AC146C7CA57D4CBE6DF3DD9C2FF40DA99EA9715CAE46B',
    'he': '8174E925CFD3D98F1E035D3164FBB40EC57A21C14C935D567FB28EDBA7CCE8F2',
    'hr': '890D9DA4DF192208C7BD25156F3ABFC50F3F3F0E4AA164F60C9DB08CDC5E558E',
    'hu': '819C4CD6CECAA50B1A31CC7222DFD7C24234E1B0B25CF67724148C9ACAFAB907',
    'id': 'B405C2950D47C3C08D42361164A127792806017EAE5E6E0D00EA3F78C5A780EA',
    'is': '7B43E6F532BEC0355ED1324ACF778CA957E75C3997541714B8D535D08AB04CDD',
    'it': 'C9C2D427501DF1FE54DB31C29789F673BE36223F754FA54667500C54EDBC7FC6',
    'ja': 'AB0ABD17FEC65EB343D28ED078B6CCBF0CE08C39E4A36504603ABCFBB7979723',
    'ka': 'AAFE6E67C125E0F0E67A1713044FE46E6B54D991B4A0CA8A85F3FC4D52B26C50',
    'kk': '0FC50462889B96240437B2E556FB71A105CACDBA8827198618FB5A56469F39BB',
    'ko': 'F938535D339FE0D65FEDDDB181B0C70AC8D51E3D6920934F1D1FA4B95E8D2815',
    'lt': '94E3DB188CE77886C757AD0800B8B3D07BF54CE74A61527B22503FC16087EFD0',
    'lv': '3F61CF90C2E27641DECDE4916C0C82E3BFC89BE58BDC177D60052B448455D2CB',
    'nl': '31727286BB1F7CE558D37E25D4E1C99F7D2E9F779F07DD32CB66CD37B8DE5C8B',
    'no': '5E7C0564458ADAD81B408417CF92C712AAD2845BB701975A54C3D8CCCDE703D8',
    'pl': '55E5004657EC7B7DCA4B6C91F25B6B5698EECE1E0D47132124D1D62ADC336A5E',
    'pt-BR': '1F81CC41E3465FCF632F4D2C2A1F4E300028E16DC97301847E4F88F253F2180A',
    'pt-PT': '3C118F4D81A5DE56E1AFC7F22D454017B7B194E31CBD7687572AEC14EFDDD43C',
    'ro': '56FDC6E14938315503985D118F59792C4323777F7E973756010A96DCA36F719D',
    'ru': 'DAE9832ED1B0D853898057B67AAFB29026A6A24AEB5D8B9597366368CFFD3BD1',
    'sk': 'D44A4C05E2C7AA67D218EFC32D9E6A37D3300D66951727F5718CE55B51BAEBB2',
    'sl': 'A6C8EFF7271E505A98A0FD56E964DCED2331BDBF7018CAD76C6441FC5953A073',
    'sq': 'BE6D35925B920939EDED7C0EC2F4609765FDA5F88098D63EAB0ECE09EED6870E',
    'sr': 'F228A108183FD797EB0F8B0E74EC217901273FF0E1A2E7BB4629BE5D7F999993',
    'sv-SE': '6C9D2C9D604F41DCBC652E8997CACAAD0460D6EEBDAB5B1D19E66C55E7E69C9E',
    'th': '4E0EABD5D6BCED1B66888E36176A101A364173F8FB32C968C4554955246A43F9',
    'tr': '50E9B3A18D7A90D5C97EEEF1215B16FB04EE17031F04C82CB7B9ABF18DEC8B99',
    'uk': 'A682B1DEB648AEED69E1947438ADB2A889C55CF9EE30EB9987B55C3E984488B7',
    'vi': 'A483C872173877CB51AB890F5FD6FF4D6926F2BEC1BF252D46A95CE72243F1AE',
    'zh-CN': '8F61CAEC02245B9BEF692405A42CA5E7FAEEDAA0EE22C0466F8964B8302A0354',
    'zh-TW': '52F95F49CE30190437EEBAA6B4D38999E3F0BA3E94EB692B27E936CE5CBBA5DD',
}

# These are the finite current material families which the Library availability
# view constructs through `row.family`. They have no B6 locale entries, so the
# English labels below are explicitly new display corrections rather than
# recovered translations.
COMPUTED_MATERIAL_FAMILY_SOURCES = (
    "source/presentation/availability.lua",
    "source/research/bob_angel_materials.lua",
    "source/research/bob_core_materials.lua",
    "source/research/bob_plates_materials.lua",
    "source/research/k2_imersite.lua",
    "source/research/k2_materials.lua",
    "source/research/py_materials.lua",
)
COMPUTED_MATERIAL_FAMILY_PATTERN = re.compile(r"research_material_[a-z_]+")
COMPUTED_MATERIAL_ENGLISH_NAMES = {
    "research_material_aluminium": "Aluminium productivity",
    "research_material_brass": "Brass productivity",
    "research_material_bronze": "Bronze productivity",
    "research_material_cobalt_steel": "Cobalt steel productivity",
    "research_material_copper_tungsten": "Copper tungsten productivity",
    "research_material_glass": "Glass productivity",
    "research_material_gold": "Gold productivity",
    "research_material_gunmetal": "Gunmetal productivity",
    "research_material_imersite": "Imersite productivity",
    "research_material_invar": "Invar productivity",
    "research_material_lead": "Lead productivity",
    "research_material_nickel": "Nickel productivity",
    "research_material_nitinol": "Nitinol productivity",
    "research_material_platinum": "Platinum productivity",
    "research_material_py_log": "Log productivity",
    "research_material_rare_metals": "Rare metals productivity",
    "research_material_silicon": "Silicon productivity",
    "research_material_silver": "Silver productivity",
    "research_material_tin": "Tin productivity",
    "research_material_titanium": "Titanium productivity",
    "research_material_zinc": "Zinc productivity",
}


def parse_cfg_text(text: str, label: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: str | None = None
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, {})
            continue
        if current is None or "=" not in raw_line:
            continue
        key, value = raw_line.split("=", 1)
        if key in sections[current]:
            raise ValueError(f"duplicate locale key {current}.{key} at {label}:{line_number}")
        sections[current][key] = value
    return sections


def parse_cfg(path: Path) -> dict[str, dict[str, str]]:
    return parse_cfg_text(path.read_text(encoding="utf-8"), str(path))


def active_source_references() -> set[str]:
    references: set[str] = set()
    for path in (ROOT / "source").rglob("*.lua"):
        for match in REFERENCE_PATTERN.finditer(path.read_text(encoding="utf-8")):
            references.add(f"{match.group('section')}.more-infinite-research.{match.group('key')}")
    return references


def computed_material_families() -> set[str]:
    families: set[str] = set()
    for relative_path in COMPUTED_MATERIAL_FAMILY_SOURCES:
        text = (ROOT / relative_path).read_text(encoding="utf-8")
        for match in COMPUTED_MATERIAL_FAMILY_PATTERN.finditer(text):
            family = match.group(0)
            if not family.endswith("__continuation"):
                families.add(family)
    return families


def retained_projection(sections: dict[str, dict[str, str]]) -> dict[str, str]:
    projection: dict[str, str] = {}
    for section, keys in B6_RETAINED_KEYS.items():
        for key in keys:
            projection[f"{section}.{key}"] = sections[section][key]
    return projection


def direct_effect_first_benefit(language: str, historical: str) -> str:
    if language == "th":
        first_benefit, separator, _ = historical.partition(" ชุดวิทยาศาสตร์")
        if not separator:
            raise ValueError(f"missing Thai direct-effect benefit boundary: {language}")
        return first_benefit
    delimiter = "。" if language in {"ja", "zh-CN", "zh-TW"} else "."
    first_benefit, separator, _ = historical.partition(delimiter)
    if not separator:
        raise ValueError(f"missing direct-effect benefit boundary: {language}")
    return first_benefit + separator


# Published 4.7.3 English keys, restricted to current native locale map and
# current standalone declarations. Native descriptors supply one technology argument.
NATIVE_SETTING_KEYS = (
    "mir-enable-base-tech", "mir-cost-base", "mir-cost-linear-increment",
    "mir-cost-growth", "mir-max-level", "mir-research-time", "mir-effect-per-level",
)
STANDALONE_SETTING_KEYS = (
    "ips-require-space-gate", "mir-science-pack-ingredient-policy",
    "mir-prefer-this-mod-for-competing-techs", "mir-use-installed-space-age-icons",
)


# Independent current visible option identities, reviewed against v4.7.3.
OPTION_VALUES = {
    "mir-adjust-vanilla-weapon-speed-techs": "off only-when-dedicated-tech-enabled always",
    "mir-automatic-productivity-action": "disabled preview apply",
    "mir-lab-incompatibility-policy": "reduce skip engine-default",
    "mir-science-pack-ingredient-policy": "configured space space-and-promethium space-age-progression official-progression mod-progression all-official all",
    "mir-prototype-productivity-cap": "engine-default percent-25 percent-50 percent-75 percent-100 percent-125 percent-150 percent-200 percent-250 percent-400 percent-500 percent-750 percent-1000 percent-2500 percent-5000 percent-10000 percent-25000 percent-100000",
    "mir-recycling-return-chance": "engine-default match-productivity-cap percent-20 percent-15 percent-12-5 percent-10 percent-7-5 percent-5 percent-2-5 percent-1 percent-0-5 percent-0-1",
}
for _name in ("mir-prototype-efficiency-cap", "mir-prototype-pollution-cap", "mir-prototype-speed-floor"):
    OPTION_VALUES[_name] = "engine-default saving-25 saving-50 saving-75 saving-90 saving-95 saving-99 saving-999 saving-9999"
for _name in ("mir-prototype-speed-cap", "mir-prototype-quality-cap"):
    OPTION_VALUES[_name] = "engine-default bonus-25 bonus-50 bonus-75 bonus-100 bonus-125 bonus-150 bonus-200 bonus-250 bonus-300 bonus-400 bonus-500 bonus-750 bonus-1000 bonus-2500 bonus-5000 bonus-10000 bonus-25000"


class LocaleCatalogueTests(unittest.TestCase):
    def test_unchanged_setting_help_restores_exact_published_translations(self) -> None:
        # Exact English values at v4.7.3 / 8643cc91bc915e008556a5315dbb0a743247e7ab
        # match today's meanings. Pin the independent historical non-English
        # projection rather than requiring an old checkout at test time.
        keys = ("ips-require-space-gate", "mir-cost-linear-increment", "mir-max-level",
                "mir-science-pack-ingredient-policy", "mir-use-installed-space-age-icons")
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")["mod-setting-description"]
        projection = {}
        for path in sorted(LOCALE_ROOT.glob("*/more-infinite-research.cfg")):
            if path.parent.name == "en":
                continue
            section = parse_cfg(path)["mod-setting-description"]
            projection[path.parent.name] = {key: section[key] for key in keys}
            for key in keys:
                self.assertNotEqual(section[key], english[key], (path.parent.name, key))
                self.assertCountEqual(re.findall(r"__\d+__", section[key]), re.findall(r"__\d+__", english[key]))
        self.assertEqual(len(projection), 49)
        encoded = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "6fda9db7d6f68e79e588e855329f987b0a62d29258a698ca766262b2d420decb")

    def test_current_option_help_restores_applicable_historical_values(self) -> None:
        keys = {f"{name}-{value}" for name, values in OPTION_VALUES.items() for value in values.split()}
        self.assertEqual(len(keys), 110)
        locale = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")
        english = locale["string-mod-setting-description"]
        self.assertEqual(set(english), keys)
        self.assertTrue(all(english[key].strip() for key in keys))
        self.assertIn("declared", english["mir-science-pack-ingredient-policy-mod-progression"])
        self.assertNotIn("Discovers", english["mir-automatic-productivity-action-apply"])
        settings = locale["mod-setting-description"]
        lab_help = [settings["mir-automatic-create-research"], settings["mir-automatic-productivity-action"],
                    settings["mir-automatic-require-reviewed-data"], english["mir-automatic-productivity-action-apply"]]
        for description in lab_help:
            self.assertIn("Lab manufacturing", description)
            self.assertIn("Factorio 2.0 and 2.1", description)
        self.assertIn("eligible", english["mir-prototype-productivity-cap-percent-25"])
        # Preserve the unchanged historical projection; changed meanings require a
        # current translation before a locale can join the complete set.
        translated = {key for key in keys if not key.startswith("mir-automatic-productivity-action-")
                      and key != "mir-science-pack-ingredient-policy-mod-progression"
                      and not key.startswith("mir-prototype-productivity-cap-percent-")}
        self.assertEqual(len(translated), 89)
        projection = {}
        for path in sorted(LOCALE_ROOT.glob("*/more-infinite-research.cfg")):
            if path.parent.name == "en":
                continue
            section = parse_cfg(path)["string-mod-setting-description"]
            expected = keys if path.parent.name in REVIEWED_COMPLETE_LOCALES else translated
            self.assertEqual(set(section), expected, path.parent.name)
            self.assertTrue(all(section[key].strip() for key in expected), path.parent.name)
            projection[path.parent.name] = {key: section[key] for key in translated}
            for key, (corrected, original) in ACCEPTED_OPTION_HELP_CORRECTIONS.get(path.parent.name, {}).items():
                self.assertEqual(section[key], corrected, (path.parent.name, key))
                projection[path.parent.name][key] = original
        # Exact v4.7.3 wording for the 89-option intersection, with corrections projected back.
        encoded = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "3b036066d1377350927cc405a05585e12a5c2e9197b5e018d03b76067571877f")

    def test_library_effect_labels_restore_the_authored_fifty_language_projection(self) -> None:
        # Published v4.7.3 mir-browser values, recovered unchanged. Keep the
        # original unit distinction without inventing new translations.
        keys = ("setting-effect-per-level", "setting-effect-per-level-percent")
        projection = {}
        for path in sorted(LOCALE_ROOT.glob("*/mir-library.cfg")):
            browser = parse_cfg(path)["mir-browser"]
            projection[path.parent.name] = {key: browser[key] for key in keys}
        self.assertEqual(len(projection), 50)
        encoded = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "46438ef947849f25a88e809902e1bc101b07a7c86d16a5f639b400633d086e4c")
        self.assertEqual(projection["en"], {keys[0]: "Effect per level", keys[1]: "Bonus per level (%)"})
        self.assertEqual(projection["de"], {keys[0]: "Wirkung pro Level", keys[1]: "Bonus pro Level (%)"})

    def test_current_settings_have_english_names_descriptions_and_arguments(self) -> None:
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")
        for section in ("mod-setting-name", "mod-setting-description"):
            for key in NATIVE_SETTING_KEYS + STANDALONE_SETTING_KEYS:
                with self.subTest(section=section, key=key):
                    value = english.get(section, {}).get(key, "")
                    self.assertTrue(value.strip(), f"missing {section}.{key}")
                    arguments = set(re.findall(r"__(\d+)__", value))
                    self.assertEqual(arguments, {"1"} if key in NATIVE_SETTING_KEYS else set())

    def test_platinum_settings_fall_back_when_the_provider_item_name_is_missing(self) -> None:
        source = (ROOT / "source/research/historical_settings.lua").read_text(encoding="utf-8")
        key = "more-infinite-research.research_material_platinum"
        self.assertRegex(source, r'"research_material_platinum",\s*\{"\?",\s*'
                         r'\{"",\s*\{"description\.productivity-bonus"\},\s*": ",\s*'
                         r'\{"item-name\.bob-platinum-plate"\}\},\s*'
                         + r'\{"technology-name\.' + re.escape(key) + r'"\}\}')
        names = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")["technology-name"]
        self.assertEqual(names[key], "Platinum productivity")

    def test_german_visible_option_is_shorter_and_startup_names_are_translated(self) -> None:
        # Actual R07 German images exposed the overlong Show option and six
        # missing startup names. A descriptor audit also exposed the native
        # level-1 cost label fallback. Rendered fit remains a separate check.
        browser = parse_cfg(LOCALE_ROOT / "de" / "mir-library.cfg")["mir-browser"]
        with self.subTest(case="shorter-visibility-option"):
            self.assertLess(len(browser["visibility-normal"]), len("Forschung in diesem Spiel"))
            self.assertIn("Spiel", browser["visibility-normal"])
        german = parse_cfg(LOCALE_ROOT / "de" / "more-infinite-research.cfg")["mod-setting-name"]
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")["mod-setting-name"]
        keys = (
            "mir-max-level-worker-robots-speed", "mir-adjust-vanilla-weapon-speed-techs",
            "mir-automatic-compiler-mode", "mir-automatic-create-research",
            "mir-automatic-require-reviewed-data", "mir-compiler-profile",
            "mir-cost-base",
        )
        tags = r"\[(?:/?font|/?color)(?:=[^\]]+)?\]"
        for key in keys:
            with self.subTest(key=key):
                self.assertIn(key, german)
                self.assertNotEqual(german[key], english[key])
                self.assertEqual(re.findall(tags, german[key]), re.findall(tags, english[key]))
                self.assertEqual(re.findall(r"__\d+__", german[key]), re.findall(r"__\d+__", english[key]))
        # Base 2.1.23's technology-name.worker-robots-speed, not a literal
        # translation of "worker robot" or a new gameplay identity.
        self.assertIn("Arbeitsroboter-Geschwindigkeit", german.get(keys[0], ""))
        with self.subTest(case="level-one-coefficient"):
            self.assertRegex(german.get("mir-cost-base", ""), r"Kostenkoeffizient.*Stufe 1")

    def test_german_queue_guidance_preserves_native_queue_authority(self) -> None:
        # RUN-04 and the English guidance: queue actions belong to the native
        # Technology screen. R07's German caption omitted that boundary.
        browser = parse_cfg(LOCALE_ROOT / "de" / "mir-library.cfg")["mir-browser"]
        guidance = browser["native-queue-guidance"]
        with self.subTest(case="native-screen-actions"):
            for term in ("Technologiefenster", "einreihen", "neu ordnen", "abbrechen"):
                self.assertIn(term, guidance)
        with self.subTest(case="read-only-library"):
            self.assertRegex(guidance, r"Bibliothek.*ändert.*Forschungswarteschlange.*nicht")
        # Native Core 2.1.23 translates force as Partei; this heading is in
        # the shared CFG rather than the separate Library CFG.
        common = parse_cfg(LOCALE_ROOT / "de" / "more-infinite-research.cfg")["mir-browser"]
        with self.subTest(case="native-force-term"):
            self.assertIn("Partei", common["queue"])
            self.assertNotIn("Force", common["queue"])

    def test_source_reference_coverage_is_finite_and_explicit(self) -> None:
        expected = {
            f"{section}.{key}"
            for section, keys in B6_RETAINED_KEYS.items()
            for key in keys
        }
        expected.add(f"technology-name.{RECIPE_PRODUCTIVITY_NAME_KEY}")
        expected.add("technology-description.more-infinite-research.material_process_unavailable")
        expected.add("technology-description.more-infinite-research.mining_drill_extraction")
        expected.add("technology-name.more-infinite-research.research_material_platinum")
        self.assertEqual(active_source_references(), expected)

    def test_all_locales_restore_the_pinned_b6_projection_without_duplicates(self) -> None:
        locale_paths = sorted(LOCALE_ROOT.glob("*/more-infinite-research.cfg"))
        self.assertEqual({path.parent.name for path in locale_paths}, set(EXPECTED_RETAINED_PROJECTION_SHA256))
        for path in locale_paths:
            language = path.parent.name
            sections = parse_cfg(path)
            projection = retained_projection(sections)
            for full_key, expected in CURRENT_TRANSLATION_OVERRIDES.get(language, {}).items():
                self.assertEqual(projection[full_key], expected, f"{language}: {full_key}")
            for full_key, (corrected, historical) in ACCEPTED_POST_B6_CORRECTIONS.get(language, {}).items():
                self.assertEqual(projection[full_key], corrected, f"{language}: {full_key}")
                if full_key == DIRECT_EFFECT_KEY:
                    self.assertEqual(corrected, direct_effect_first_benefit(language, historical), language)
                projection[full_key] = historical
            actual = hashlib.sha256(
                json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest().upper()
            self.assertEqual(actual, EXPECTED_RETAINED_PROJECTION_SHA256[language], language)

    def test_drill_manufacturing_labels_distinguish_extracting_resources(self) -> None:
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")
        german = parse_cfg(LOCALE_ROOT / "de" / "more-infinite-research.cfg")
        self.assertEqual(
            english["technology-name"]["more-infinite-research.research_mining_drill"],
            "Mining-drill manufacturing productivity",
        )
        self.assertEqual(
            german["technology-name"]["more-infinite-research.research_mining_drill"],
            "Produktivität bei der Herstellung von Erzförderern",
        )
        guidance = "more-infinite-research.mining_drill_extraction"
        self.assertIn("placed drills", english["technology-description"][guidance])
        self.assertIn("Mining productivity", english["technology-description"][guidance])
        self.assertIn("platzierter Erzförderer", german["technology-description"][guidance])
        self.assertIn("Bergbau-Produktivität", german["technology-description"][guidance])
        french = parse_cfg(LOCALE_ROOT / "fr" / "more-infinite-research.cfg")
        spanish = parse_cfg(LOCALE_ROOT / "es-ES" / "more-infinite-research.cfg")
        self.assertIn("fabrication des foreuses", french["technology-name"]["more-infinite-research.research_mining_drill"])
        self.assertIn("foreuses placées", french["technology-description"][guidance])
        self.assertIn("fabricación de perforadoras", spanish["technology-name"]["more-infinite-research.research_mining_drill"])
        russian = parse_cfg(LOCALE_ROOT / "ru" / "more-infinite-research.cfg")
        self.assertEqual(russian["technology-name"]["more-infinite-research.research_mining_drill"], "Продуктивность производства буров")
        self.assertEqual(russian["technology-name"]["more-infinite-research.research_steel"], "Продуктивность стальных плит")
        self.assertIn("добычи установленных буров", russian["technology-description"][guidance])
        self.assertIn("perforadoras colocadas", spanish["technology-description"][guidance])
        italian = parse_cfg(LOCALE_ROOT / "it" / "more-infinite-research.cfg")
        brazilian = parse_cfg(LOCALE_ROOT / "pt-BR" / "more-infinite-research.cfg")
        self.assertIn("fabbricazione delle trivelle", italian["technology-name"]["more-infinite-research.research_mining_drill"])
        self.assertIn("trivelle posizionate", italian["technology-description"][guidance])
        self.assertIn("fabricação de mineradoras", brazilian["technology-name"]["more-infinite-research.research_mining_drill"])
        self.assertIn("mineradoras instaladas", brazilian["technology-description"][guidance])
        polish = parse_cfg(LOCALE_ROOT / "pl" / "more-infinite-research.cfg")
        czech = parse_cfg(LOCALE_ROOT / "cs" / "more-infinite-research.cfg")
        self.assertIn("produkcji wiertnic", polish["technology-name"]["more-infinite-research.research_mining_drill"])
        self.assertIn("postawionych wiertnic", polish["technology-description"][guidance])
        self.assertIn("výroby těžebních vrtáků", czech["technology-name"]["more-infinite-research.research_mining_drill"])
        self.assertIn("umístěných těžebních vrtáků", czech["technology-description"][guidance])
        self.assertEqual(
            english["technology-name"]["more-infinite-research.research_steel"],
            "Steel plate productivity",
        )

    def test_hidden_k2_state_carrier_has_the_reviewed_localized_title(self) -> None:
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")
        self.assertEqual(english["technology-name"][RECIPE_PRODUCTIVITY_NAME_KEY], RECIPE_PRODUCTIVITY_ENGLISH_NAME)
        for path in sorted(LOCALE_ROOT.glob("*/more-infinite-research.cfg")):
            if path.parent.name == "en":
                continue
            sections = parse_cfg(path)
            names = sections.get("technology-name", {})
            if path.parent.name in REVIEWED_COMPLETE_LOCALES:
                self.assertTrue(names[RECIPE_PRODUCTIVITY_NAME_KEY].strip(), path.parent.name)
                self.assertNotEqual(names[RECIPE_PRODUCTIVITY_NAME_KEY], RECIPE_PRODUCTIVITY_ENGLISH_NAME)
            else:
                self.assertNotIn(RECIPE_PRODUCTIVITY_NAME_KEY, names, path.parent.name)

    def test_computed_material_family_labels_are_finite_and_localized_when_reviewed(self) -> None:
        provider_caption_families = {
            "research_material_glycerol",
            "research_material_hydrochloric_acid",
            "research_material_hydrofluoric_acid",
            "research_material_nitric_acid",
        }
        self.assertEqual(computed_material_families(), set(COMPUTED_MATERIAL_ENGLISH_NAMES) | provider_caption_families)
        english = parse_cfg(LOCALE_ROOT / "en" / "more-infinite-research.cfg")
        names = english["technology-name"]
        for family in provider_caption_families:
            # The combined pipeline independently compares these captions
            # with the localized provider names in the startup declarations.
            self.assertNotIn(f"more-infinite-research.{family}", names)
        for family, expected in COMPUTED_MATERIAL_ENGLISH_NAMES.items():
            self.assertEqual(names[f"more-infinite-research.{family}"], expected, family)
        for path in sorted(LOCALE_ROOT.glob("*/more-infinite-research.cfg")):
            if path.parent.name == "en":
                continue
            names = parse_cfg(path).get("technology-name", {})
            for family in COMPUTED_MATERIAL_ENGLISH_NAMES:
                key = f"more-infinite-research.{family}"
                if path.parent.name in REVIEWED_COMPLETE_LOCALES:
                    self.assertTrue(names[key].strip(), (path.parent.name, key))
                    self.assertNotEqual(names[key], COMPUTED_MATERIAL_ENGLISH_NAMES[family])
                else:
                    self.assertNotIn(key, names, path.parent.name)

    def test_reviewed_complete_locales_cover_current_keys_and_arguments(self) -> None:
        for language in sorted(REVIEWED_COMPLETE_LOCALES):
            for name in ("mir-library.cfg", "more-infinite-research.cfg"):
                english = parse_cfg(LOCALE_ROOT / "en" / name)
                current = parse_cfg(LOCALE_ROOT / language / name)
                for section, entries in english.items():
                    for key, value in entries.items():
                        with self.subTest(language=language, file=name, section=section, key=key):
                            actual = current[section][key]
                            self.assertTrue(actual.strip())
                            self.assertCountEqual(re.findall(r"__\d+__", actual), re.findall(r"__\d+__", value))
                if name == "mir-library.cfg":
                    for key in ("production-scope-force", "recipe-list-only-hint"):
                        self.assertNotEqual(current["mir-browser"][key], english["mir-browser"][key], (language, key))
        german = parse_cfg(LOCALE_ROOT / "de" / "mir-library.cfg")["mir-browser"]
        self.assertEqual(german["status-missing"], "Für diese Partei nicht verfügbar")
        self.assertEqual(german["context-queue-position"], "Erste Position in der Warteschlange: __1__")
        self.assertIn("alle Oberflächen", german["production-scope-force"])
        self.assertIn("Rezeptlexikon", german["recipe-list-only-hint"])
        settings = parse_cfg(LOCALE_ROOT / "de" / "more-infinite-research.cfg")
        self.assertEqual(settings["technology-name"][RECIPE_PRODUCTIVITY_NAME_KEY], "Rezeptproduktivität")
        self.assertEqual(settings["technology-name"]["more-infinite-research.research_material_copper_tungsten"],
                         "Kupfer-Wolfram-Produktivität")
        self.assertIn("Wachstumsfaktor^(N - 1)", settings["mod-setting-description"]["mir-cost-base"])
        self.assertIn("Prozentpunkte", settings["mod-setting-description"]["mir-effect-per-level"])
        self.assertIn("Keine abgeleiteten Fortschritte", settings["string-mod-setting-description"]["mir-science-pack-ingredient-policy-mod-progression"])
        for language, lead, logs, formula, percent, manufacture in (
            ("fr", "Productivité du plomb", "Productivité des troncs d'arbre", "croissance^(N - 1)",
             "points de pourcentage", "fabrication des laboratoires"),
            ("es-ES", "Productividad de plomo", "Productividad de troncos", "crecimiento^(N - 1)",
             "puntos porcentuales", "fabricación de laboratorios"),
            ("it", "Produttività del piombo", "Produttività dei tronchi", "crescita^(N - 1)",
             "punti percentuali", "fabbricazione di laboratori"),
            ("pt-BR", "Produtividade de chumbo", "Produtividade de troncos", "crescimento^(N - 1)",
             "pontos percentuais", "fabricação de laboratórios"),
            ("pl", "Produktywność ołowiu", "Produktywność kłód", "wzrostu^(N - 1)",
             "punktach procentowych", "produkcji laboratoriów"),
            ("cs", "Produktivita olova", "Produktivita kmenů", "růstu^(N - 1)",
             "procentní body", "výroby laboratoří"),
            ("nl", "Productiviteit van lood", "Productiviteit van boomstammen", "groeifactor^(N - 1)",
             "procentpunten", "productie van laboratoria"),
            ("sv-SE", "Blyproduktivitet", "Trästocksproduktivitet", "growth^(N - 1)",
             "procentenheter", "tillverkning av laboratorier"),
            ("ja", "鉛の生産性", "原木の生産性", "増加倍率^(N - 1)",
             "パーセントポイント", "研究所製造研究"),
            ("ko", "납 생산성", "통나무 생산성", "증가 배율^(N - 1)",
             "퍼센트포인트", "연구소 제조 연구"),
            ("ru", "Продуктивность свинца", "Продуктивность брёвен", "в степени (N - 1)",
             "процентных пунктах", "производства лабораторий"),
            ("tr", "Kurşun verimliliği", "Tomruk verimliliği", "büyüme^(N - 1)",
             "yüzde puan", "Laboratuvar üretimi"),
            ("uk", "Продуктивність свинцю", "Продуктивність колод", "growth^(N - 1)",
             "відсоткові пункти", "виробництва лабораторій"),
            ("zh-CN", "铅产能", "原木产能", "增长倍率^(N - 1)", "百分点", "研究中心制造"),
            ("zh-TW", "鉛生產力", "原木生產力", "成長倍率^(N - 1)", "百分點", "研究中心製造"),
            ('pt-PT', 'Produtividade de chumbo', 'Produtividade de troncos', 'crescimento^(N - 1)', 'pontos percentuais', 'fabrico de laboratórios'),
            ('da', 'Blyproduktivitet', 'Træstammeproduktivitet', 'vækst^(N - 1)', 'procentpoint', 'fremstilling af laboratorier'),
            ('no', 'Blyproduktivitet', 'Tømmerstokkproduktivitet', 'vekst^(N - 1)', 'prosentpoeng', 'produksjon av laboratorier'),
            ('fi', 'Lyijyn tuottavuus', 'Puutukkien tuottavuus', 'kasvukerroin^(N - 1)', 'prosenttiyksikkö', 'laboratorioiden valmistustutkimuksen'),
            ('ro', 'Productivitatea plumbului', 'Productivitatea buștenilor', 'creștere^(N - 1)', 'puncte procentuale', 'fabricarea laboratoarelor'),
            ('hu', 'Ólomtermelékenység', 'Rönktermelékenység', 'növekedési tényező^(N - 1)', 'százalékpont', 'laboratóriumok gyártásának'),
            ('sk', 'Produktivita olova', 'Produktivita kmeňov stromov', 'growth^(N - 1)', 'percentuálne body', 'výroby laboratórií'),
            ('sl', 'Produktivnost svinca', 'Produktivnost drevesnih debel', 'growth^(N - 1)', 'odstotne točke', 'izdelave laboratorijev'),
            ('hr', 'Produktivnost olova', 'Produktivnost trupaca', 'rast^(N - 1)', 'postotnim bodovima', 'proizvodnje laboratorija'),
            ('sr', 'Продуктивност олова', 'Продуктивност трупаца', 'раст^(N - 1)', 'процентним поенима', 'производње лабораторија'),
            ('bg', 'Производителност на оловото', 'Производителност на дървените трупи', 'растеж^(N - 1)', 'процентни пунктове', 'производство на лаборатории'),
            ('be', 'Прадукцыйнасць свінцу', 'Прадукцыйнасць драўляных бярвенняў', 'росту^(N - 1)', 'працэнтныя пункты', 'вытворчасці лабараторый'),
            ('af', 'Loodproduktiwiteit', 'Produktiwiteit van houtstompe', 'groeifaktor^(N - 1)', 'persentasiepunte', 'laboratoriumvervaardiging'),
            ('ca', 'Productivitat del plom', 'Productivitat dels troncs', 'growth^(N - 1)', 'punts percentuals', 'fabricació de laboratoris'),
            ('eo', 'Produktiveco de plumbo', 'Produktiveco de arbotrunkoj', 'growth^(N - 1)', 'procentpunktojn', 'fabrikado de laboratorioj'),
            ('et', 'Plii produktiivsus', 'Palkide produktiivsus', 'growth^(N - 1)', 'protsendipunktides', 'laborite tootmise'),
            ('fy-NL', 'Leadproduktiviteit', 'Beamstammeproduktiviteit', 'growth^(N - 1)', 'persintaazjepunten', 'meitsjen fan laboratoaria'),
            ('is', 'Framleiðni blýs', 'Framleiðni trjábola', 'growth^(N - 1)', 'prósentustigum', 'framleiðslu rannsóknarstofa'),
            ('ga-IE', 'Táirgiúlacht luaidhe', 'Táirgiúlacht lomán', 'growth^(N - 1)', 'pointí céatadáin', 'mhonarú saotharlann'),
            ('ar', 'إنتاجية الرصاص', 'إنتاجية جذوع الخشب', 'معامل النمو^(N - 1)', 'نقاط مئوية', 'تصنيع المختبرات'),
            ('fa', 'بهره\u200cوری سرب', 'بهره\u200cوری کنده\u200cهای چوب', 'ضریب رشد^(N - 1)', 'واحدهای درصد', 'ساخت آزمایشگاه'),
            ('he', 'פרודוקטיביות עופרת', 'פרודוקטיביות בולי עץ', 'מקדם גדילה^(N - 1)', 'נקודות אחוז', 'ייצור מעבדות'),
            ('el', 'Παραγωγικότητα μολύβδου', 'Παραγωγικότητα κορμών ξύλου', 'ανάπτυξης^(N - 1)', 'ποσοστιαίες μονάδες', 'κατασκευής εργαστηρίων'),
            ('ka', 'ტყვიის პროდუქტიულობა', 'მორების პროდუქტიულობა', 'ზრდა^(N - 1)', 'პროცენტულ პუნქტებს', 'ლაბორატორიების წარმოების'),
            ('kk', 'Қорғасынның өнімділігі', 'Бөренелердің өнімділігі', 'өсу^(N - 1)', 'пайыздық тармақтармен', 'зертхана өндіру'),
            ('sq', 'Produktiviteti i plumbit', 'Produktiviteti i trungjeve', 'rritja^(N - 1)', 'pikë përqindjeje', 'prodhimin e laboratorëve'),
            ('eu', 'Berunaren produktibitatea', 'Enborren produktibitatea', 'hazkundea^(N - 1)', 'ehuneko-puntuak', 'laborategiak fabrikatzeko'),
            ('fil', 'Produktibidad ng tingga', 'Produktibidad ng troso', 'paglago^(N - 1)', 'puntos ng porsiyento', 'pagmamanupaktura ng laboratoryo'),
            ('id', 'Produktivitas timbal', 'Produktivitas gelondongan kayu', 'pertumbuhan^(N - 1)', 'poin persentase', 'pembuatan laboratorium'),
            ('lt', 'Švino produktyvumas', 'Rąstų produktyvumas', 'augimo^(N - 1)', 'procentiniai punktai', 'laboratorijų gamybos'),
            ('lv', 'Svina produktivitāte', 'Baļķu produktivitāte', 'pieaugumu^(N - 1)', 'procentpunktus', 'laboratoriju ražošanas'),
            ('th', 'ผลิตภาพตะกั่ว', 'ผลิตภาพท่อนไม้', 'อัตราเติบโต^(N - 1)', 'จุดเปอร์เซ็นต์', 'การผลิตห้องทดลอง'),
            ('vi', 'Năng suất chì', 'Năng suất gỗ khúc', 'hệ số tăng^(N - 1)', 'điểm phần trăm', 'chế tạo phòng thí nghiệm'),
        ):
            settings = parse_cfg(LOCALE_ROOT / language / "more-infinite-research.cfg")
            self.assertEqual(settings["technology-name"]["more-infinite-research.research_material_lead"], lead)
            self.assertEqual(settings["technology-name"]["more-infinite-research.research_material_py_log"], logs)
            self.assertIn(formula, settings["mod-setting-description"]["mir-cost-base"])
            self.assertIn(percent, settings["mod-setting-description"]["mir-effect-per-level"])
            self.assertIn(manufacture, settings["mod-setting-description"]["mir-automatic-create-research"])
            self.assertIn("/mir-worker-storage-recovery <prepare|prepare-removal|cancel-removal|resume [force-name]>",
                          settings["mir-command"]["worker-storage-recovery"])

    def test_reviewed_library_uses_current_player_semantics(self) -> None:
        for language, title, ordering, scope, guidance, seconds in (
            ("ja", "掘削機製造の生産性", "並び順", "利用可否", "勢力の研究キューを変更しません", "秒"),
            ("ko", "채굴 드릴 제조 생산성", "정렬 순서", "사용 가능 여부", "세력 연구 대기열을 변경하지 않습니다", "초"),
            ("pl", "Produktywność produkcji wiertnic górniczych", "Kolejność sortowania", "Dostępność", "nie zmienia kolejki badań frakcji", "s"),
            ("cs", "Produktivita výroby těžebních vrtáků", "Pořadí řazení", "Dostupnost", "nemění výzkumnou frontu týmu", "s"),
            ("nl", "Productiviteit bij de productie van mijnbouwboren", "Sorteervolgorde", "Beschikbaarheid", "onderzoekswachtrij van het team niet", "s"),
            ("sv-SE", "Produktivitet vid tillverkning av gruvborrar", "Sorteringsordning", "Tillgänglighet", "ändrar inte lagets forskningskö", "s"),
            ("tr", "Maden sondajı imalat verimliliği", "Sıralama", "Kullanılabilirlik", "takımın araştırma kuyruğunu değiştirmez", "s"),
            ("uk", "Продуктивність виробництва гірничих бурів", "Сортування", "Доступність", "не змінює черги досліджень команди", "с"),
            ("zh-CN", "采矿机制造产能", "排序", "可用性", "不会更改阵营研究队列", "秒"),
            ("zh-TW", "採礦鑽機製造生產力", "排序", "可用性", "不會變更陣營的研究佇列", "秒"),
            ('pt-PT', 'Produtividade do fabrico de perfuradoras mineiras', 'Ordenação', 'Disponibilidade', 'não altera a fila de investigação da equipa', 's'),
            ('da', 'Produktivitet ved fremstilling af minebor', 'Sortering', 'Tilgængelighed', 'ændrer ikke holdets forskningskø', 's'),
            ('no', 'Produktivitet ved produksjon av gruvebor', 'Sortering', 'Tilgjengelighet', 'endrer ikke lagets forskningskø', 's'),
            ('fi', 'Kaivosporien valmistuksen tuottavuus', 'Järjestys', 'Saatavuus', 'ei muuta joukkueen tutkimusjonoa', 's'),
            ('ro', 'Productivitatea fabricării instalațiilor de minerit', 'Ordine', 'Disponibilitate', 'nu modifică coada echipei', 's'),
            ('hu', 'Bányafúrók gyártásának termelékenysége', 'Sorrend', 'Elérhetőség', 'nem módosítja a csapat várólistáját', 's'),
            ('sk', 'Produktivita výroby ťažobných vrtákov', 'Zoradenie', 'Dostupnosť', 'Táto knižnica nemení poradie výskumu tímu.', 's'),
            ('sl', 'Produktivnost izdelave rudarskih vrtalnikov', 'Vrstni red', 'Razpoložljivost', 'Ta knjižnica ne spreminja čakalne vrste ekipe.', 's'),
            ('hr', 'Produktivnost proizvodnje rudarskih bušilica', 'Redoslijed', 'Dostupnost', 'Ova knjižnica ne mijenja red čekanja ekipe.', 's'),
            ('sr', 'Продуктивност производње рударских бушилица', 'Редослед', 'Доступност', 'Ова библиотека не мења ред чекања тима.', 's'),
            ('bg', 'Производителност при производството на минни бормашини', 'Подреждане', 'Достъпност', 'не променя опашката за изследвания на отбора', 'с'),
            ('be', 'Прадукцыйнасць вытворчасці горных свідраў', 'Сартаванне', 'Даступнасць', 'не змяняе чаргу даследаванняў каманды', 'с'),
            ('af', 'Produktiwiteit van mynboorvervaardiging', 'Sorteervolgorde', 'Beskikbaarheid', 'verander nie die span se navorsingswaglys nie', 's'),
            ('ca', 'Productivitat de la fabricació de perforadores mineres', 'Ordre', 'Disponibilitat', 'Aquesta biblioteca no modifica la cua de recerca de l’equip.', 's'),
            ('eo', 'Produktiveco de fabrikado de minboriloj', 'Ordigo', 'Havebleco', 'Ĉi tiu biblioteko ne ŝanĝas la esplorvicon de la teamo.', 's'),
            ('et', 'Kaevanduspuuride tootmise produktiivsus', 'Sortimisjärjestus', 'Saadavus', 'Teek ei muuda meeskonna uuringujärjekorda.', 's'),
            ('fy-NL', 'Produktiviteit fan it meitsjen fan mynbouboarren', 'Folchoarder', 'Beskikberens', 'Dizze bibleteek feroaret de ûndersykswachtrige fan it team net.', 's'),
            ('is', 'Framleiðni við smíði námbora', 'Röðun', 'Framboð', 'Þetta safn breytir ekki rannsóknarbiðröð liðsins.', 's'),
            ('ga-IE', 'Táirgiúlacht mhonarú druileanna mianadóireachta', 'Sórtáil', 'Infhaighteacht', 'Ní athraíonn an leabharlann seo scuaine taighde na foirne.', 's'),
            ('ar', 'إنتاجية تصنيع آلات التعدين', 'ترتيب الفرز', 'التوفر', 'لا تغير هذه المكتبة قائمة انتظار أبحاث الفريق', 's'),
            ('fa', 'بهره\u200cوری ساخت دستگاه حفاری معدن', 'ترتیب مرتب\u200cسازی', 'در دسترس بودن', 'این کتابخانه صف پژوهش تیم را تغییر نمی\u200cدهد', 'س'),
            ('he', 'פרודוקטיביות ייצור מקדחי כרייה', 'סדר מיון', 'זמינות', 'ספרייה זו אינה משנה את תור המחקרים של הצוות', 'ס'),
            ('el', 'Παραγωγικότητα κατασκευής τρυπανιών εξόρυξης', 'Σειρά ταξινόμησης', 'Διαθεσιμότητα', 'δεν αλλάζει την ουρά έρευνας της ομάδας', 'δευτ.'),
            ('ka', 'სამთო საბურღების წარმოების პროდუქტიულობა', 'დახარისხების წესი', 'ხელმისაწვდომობა', 'ეს ბიბლიოთეკა გუნდის კვლევის რიგს არ ცვლის.', 'ს'),
            ('kk', 'Кен бұрғыларын өндіру өнімділігі', 'Сұрыптау реті', 'Қол жетімділік', 'Бұл кітапхана команданың зерттеу кезегін өзгертпейді.', 'с'),
            ('sq', 'Produktiviteti i prodhimit të shpuesve minerarë', 'Rendi i renditjes', 'Disponueshmëria', 'Kjo bibliotekë nuk ndryshon radhën e kërkimit të ekipit.', 's'),
            ('eu', 'Meatze-zulagailuak fabrikatzearen produktibitatea', 'Ordenatzeko irizpidea', 'Eskuragarritasuna', 'ez du taldearen ikerketa-ilara aldatzen', 's'),
            ('fil', 'Produktibidad ng paggawa ng mining drill', 'Ayos ng pagkakasunod', 'Ang pagkakaroon ng pananaliksik', 'Hindi binabago ng library na ito ang pila ng pangkat', 's'),
            ('id', 'Produktivitas pembuatan bor pertambangan', 'Urutan penyortiran', 'Ketersediaan', 'tidak mengubah antrean penelitian tim', 's'),
            ('lt', 'Kasybos gręžtuvų gamybos produktyvumas', 'Rikiavimo tvarka', 'Prieinamumas', 'nekeičia komandos tyrimų eilės', 's'),
            ('lv', 'Ieguves urbju ražošanas produktivitāte', 'Kārtošanas secība', 'Pieejamība', 'nemaina komandas izpētes rindu', 's'),
            ('th', 'ผลิตภาพการผลิตเครื่องขุด', 'ลำดับการจัดเรียง', 'มีจำหน่าย', 'คลังวิจัยนี้ไม่เปลี่ยนคิววิจัยของฝ่าย', 's'),
            ('vi', 'Năng suất chế tạo máy khoan', 'Thứ tự sắp xếp', 'Sẵn có', 'Thư viện này không thay đổi hàng đợi nghiên cứu của phe', 's'),
        ):
            settings = parse_cfg(LOCALE_ROOT / language / "more-infinite-research.cfg")
            library = parse_cfg(LOCALE_ROOT / language / "mir-library.cfg")["mir-browser"]
            self.assertEqual(settings["technology-name"]["more-infinite-research.research_mining_drill"], title)
            self.assertEqual(library["filter-order"], ordering)
            self.assertEqual(library["availability"], scope)
            self.assertIn(guidance, library["native-queue-guidance"])
            self.assertIn(r"\n", library["research-cost"])
            self.assertIn(seconds, library["research-cost"])
            self.assertNotIn(r"\N", library["research-cost"])
        for language, search, queue in (
            ("pl", "Szukaj w ustawieniach", "Bieżąca kolejka badań frakcji:"),
            ("cs", "Hledat v nastavení", "Aktuální výzkumná fronta týmu:"),
            ("nl", "Instellingen zoeken", "Huidige onderzoekswachtrij van het team:"),
            ("sv-SE", "Sök i inställningarna", "Lagets aktuella forskningskö:"),
            ("tr", "Ayarları ara", "Takımın mevcut araştırma kuyruğu:"),
            ("uk", "Пошук налаштувань", "Поточна черга досліджень команди:"),
            ("zh-CN", "搜索设置", "当前阵营研究队列："),
            ("zh-TW", "搜尋設定", "目前陣營研究佇列："),
            ('pt-PT', 'Procurar configurações', 'Fila de investigação atual da equipa:'),
            ('da', 'Søg i indstillinger', 'Holdets aktuelle forskningskø:'),
            ('no', 'Søk i innstillinger', 'Lagets gjeldende forskningskø:'),
            ('fi', 'Hae asetuksia', 'Joukkueen nykyinen tutkimusjono:'),
            ('ro', 'Caută setări', 'Coada de cercetare a echipei:'),
            ('hu', 'Beállítások keresése', 'A csapat jelenlegi kutatási várólistája:'),
            ('sk', 'Hľadať nastavenia', 'Aktuálne poradie výskumu tímu:'),
            ('sl', 'Iskanje nastavitev', 'Trenutna čakalna vrsta ekipe:'),
            ('hr', 'Pretraži postavke', 'Trenutačni red čekanja ekipe:'),
            ('sr', 'Претражи подешавања', 'Тренутни ред чекања тима:'),
            ('bg', 'Търсене на настройки', 'Текуща опашка за изследвания на отбора:'),
            ('be', 'Пошук налад', 'Бягучая чарга даследаванняў каманды:'),
            ('af', 'Soek instellings', 'Huidige navorsingswaglys van die span:'),
            ('ca', 'Cerca a la configuració', 'Cua de recerca actual de l’equip:'),
            ('eo', 'Serĉu agordojn', 'Nuna esplorvico de la teamo:'),
            ('et', 'Otsi seadeid', 'Meeskonna praegune uuringujärjekord:'),
            ('fy-NL', 'Ynstellings sykje', 'Hjoeddeiske ûndersykswachtrige fan it team:'),
            ('is', 'Leita í stillingum', 'Núverandi rannsóknarbiðröð liðsins:'),
            ('ga-IE', 'Cuardaigh socruithe', 'Scuaine taighde reatha na foirne:'),
            ('ar', 'البحث في الإعدادات', 'قائمة انتظار أبحاث الفريق الحالية:'),
            ('fa', 'جست\u200cوجو در تنظیمات', 'صف فعلی پژوهش تیم:'),
            ('he', 'חיפוש בהגדרות', 'תור המחקרים הנוכחי של הצוות:'),
            ('el', 'Αναζήτηση ρυθμίσεων', 'Τρέχουσα ουρά έρευνας της ομάδας:'),
            ('ka', 'პარამეტრების ძებნა', 'გუნდის კვლევის მიმდინარე რიგი:'),
            ('kk', 'Параметрлерді іздеу', 'Команданың ағымдағы зерттеу кезегі:'),
            ('sq', 'Kërko në cilësime', 'Radha aktuale e kërkimit të ekipit:'),
            ('eu', 'Bilatu ezarpenak', 'Taldearen uneko ikerketa-ilara:'),
            ('fil', 'Hanapin ang mga setting', 'Kasalukuyang pila ng pananaliksik ng pangkat:'),
            ('id', 'Cari pengaturan', 'Antrean penelitian tim saat ini:'),
            ('lt', 'Ieškoti nustatymų', 'Dabartinė komandos tyrimų eilė:'),
            ('lv', 'Meklēt iestatījumus', 'Pašreizējā komandas izpētes rinda:'),
            ('th', 'ค้นหาการตั้งค่า', 'คิววิจัยปัจจุบันของฝ่าย:'),
            ('vi', 'Tìm cài đặt', 'Hàng đợi nghiên cứu hiện tại của phe:'),
        ):
            settings = parse_cfg(LOCALE_ROOT / language / "more-infinite-research.cfg")
            library = parse_cfg(LOCALE_ROOT / language / "mir-library.cfg")["mir-browser"]
            self.assertEqual(library["search-settings"], search)
            self.assertEqual(settings["mir-browser"]["queue"], queue)

        for language, space_promethium, apply, coverage in (
            ("tr", "Uzay ve prometyum bilim paketlerini ekle", "Güvenli değişiklikleri uygula", "Yalnızca eşdeğer araştırma etkinse"),
            ("uk", "Додати космічні та прометієві наукові пакети", "Застосувати безпечні зміни", "Лише за наявності ввімкненого дослідження з рівноцінним ефектом"),
            ("zh-CN", "添加太空科技包和钷科技包", "应用安全更改", "仅在启用替代研究时"),
            ("zh-TW", "加入太空科技包與鉕科技包", "套用安全變更", "僅在啟用替代研究時"),
            ('pt-PT', 'Adicionar pacotes científicos espaciais e de promécio', 'Aplicar alterações seguras', 'Apenas se existir investigação de substituição ativa'),
            ('da', 'Tilføj rum- og promethiumforskningspakker', 'Anvend sikre ændringer', 'Kun når en erstatningsbonus findes'),
            ('no', 'Legg til rom- og promethiumforskningspakker', 'Bruk sikre endringer', 'Bare når en erstatningsbonus finnes'),
            ('fi', 'Lisää avaruus- ja prometiumtiedepaketteja', 'Ota käyttöön turvallisia muutoksia', 'Vain käytössä olevan korvaavan tutkimuksen kanssa'),
            ('ro', 'Adaugă pachete științifice spațiale și cu prometiu', 'Aplicați modificări sigure', 'Doar dacă există un efect de înlocuire'),
            ('hu', 'Űr- és prométiumtudományos csomagok hozzáadása', 'Alkalmazza a biztonságos változtatásokat', 'Csak biztosított helyettesítő hatás esetén'),
            ('sk', 'Pridať vesmírne a prométiové vedecké balíčky', 'Použiť bezpečné zmeny', 'Len pri zabezpečenej náhrade účinku'),
            ('sl', 'Dodaj vesoljske in prometijeve znanstvene pakete', 'Uporabi varne spremembe', 'Samo ob zagotovljenem nadomestnem učinku'),
            ('hr', 'Dodaj svemirske i prometijske znanstvene pakete', 'Primijeni sigurne promjene', 'Samo uz odgovarajući zamjenski učinak'),
            ('sr', 'Додај свемирске и прометијумске научне пакете', 'Примени безбедне промене', 'Само уз одговарајући заменски ефекат'),
            ('bg', 'Добавяне на космически и прометиеви научни пакети', 'Прилагане на безопасни промени', 'Само при включено заместващо изследване'),
            ('be', 'Дадаць касмічныя і праметыевыя навуковыя пакеты', 'Ужыць бяспечныя змены', 'Толькі калі ўключана замяшчальнае даследаванне'),
            ('af', 'Voeg ruimte- en prometiumwetenskappakke by', 'Pas veilige veranderinge toe', 'Slegs wanneer vervangingsnavorsing aktief is'),
            ('ca', 'Afegeix paquets científics espacials i de prometi', 'Aplica canvis segurs', 'Només si hi ha un efecte substitutiu'),
            ('eo', 'Aldonu spacajn kaj prometiajn sciencajn pakaĵojn', 'Apliki sekurajn ŝanĝojn', 'Nur kiam anstataŭa efiko estas certigita'),
            ('et', 'Lisa kosmose- ja promeetiumiteaduspakid', 'Rakendage ohutuid muudatusi', 'Ainult tagatud asendusmõjuga'),
            ('fy-NL', 'Foegje romte- en promethiumwittenskippakken ta', 'Feilige wizigingen tapasse', 'Allinnich as it ferfangende effekt garandearre is'),
            ('is', 'Bæta við geim- og prómetíumvísindapökkum', 'Notaðu öruggar breytingar', 'Aðeins þegar staðgengilsáhrif eru tryggð'),
            ('ga-IE', 'Cuir pacáistí eolaíochta spáis agus próiméitiam leis', 'Cuir athruithe sábháilte i bhfeidhm', 'Ach amháin má tá éifeacht athsholáthair ann'),
            ('ar', 'إضافة حزم علوم الفضاء والبروميثيوم', 'تطبيق التغييرات الآمنة', 'فقط عند توفر تأثير بديل مطابق'),
            ('fa', 'افزودن بسته\u200cهای علمی فضایی و پرومتیوم', 'تغییرات ایمن را اعمال کنید', 'فقط در صورت وجود اثر جایگزین دقیق'),
            ('he', 'הוספת חבילות מדע חלל ופרומתיום', 'החל שינויים בטוחים', 'רק כאשר קיימת השפעה חלופית תואמת'),
            ('el', 'Προσθήκη διαστημικών επιστημονικών πακέτων και πακέτων προμεθίου', 'Εφαρμόστε ασφαλείς αλλαγές', 'Μόνο όταν υπάρχει ακριβές αποτέλεσμα αντικατάστασης'),
            ('ka', 'კოსმოსური და პრომეთიუმის სამეცნიერო პაკეტების დამატება', 'გამოიყენეთ უსაფრთხო ცვლილებები', 'მხოლოდ ზუსტი შემცვლელი ეფექტის არსებობისას'),
            ('kk', 'Ғарыштық және прометий ғылым пакеттерін қосу', 'Қауіпсіз өзгертулерді қолданыңыз', 'Тек дәл алмастыру әсері болғанда'),
            ('sq', 'Shto paketa shkencore hapësinore dhe të prometiumit', 'Aplikoni ndryshime të sigurta', 'Vetëm kur ka efekt të saktë zëvendësues'),
            ('eu', 'Gehitu espazioko eta prometiozko zientzia-paketeak', 'Aplikatu aldaketa seguruak', 'Ordezko ikerketa aktibo dagoenean soilik'),
            ('fil', 'Magdagdag ng space at promethium science pack', 'Ilapat ang mga ligtas na pagbabago', 'Tanging kapag may aktibong kapalit na pananaliksik'),
            ('id', 'Tambahkan paket sains antariksa dan prometium', 'Terapkan perubahan yang aman', 'Hanya saat penelitian pengganti aktif'),
            ('lt', 'Pridėti kosminių ir prometio mokslo paketų', 'Taikykite saugius pakeitimus', 'Tik kai įjungti pakaitiniai tyrimai'),
            ('lv', 'Pievienot kosmosa un prometija zinātnes pakotnes', 'Lietojiet drošas izmaiņas', 'Tikai tad, ja aizstājošā izpēte ir iespējota'),
            ('th', 'เพิ่มชุดวิทยาศาสตร์อวกาศและโพรมีเทียม', 'ใช้การเปลี่ยนแปลงที่ปลอดภัย', 'เฉพาะเมื่อเปิดใช้การวิจัยทดแทน'),
            ('vi', 'Thêm gói khoa học vũ trụ và promethium', 'Áp dụng các thay đổi an toàn', 'Chỉ khi nghiên cứu thay thế được bật'),
        ):
            settings = parse_cfg(LOCALE_ROOT / language / "more-infinite-research.cfg")
            self.assertEqual(settings["string-mod-setting"]["mir-science-pack-ingredient-policy-space-and-promethium"], space_promethium)
            self.assertEqual(settings["string-mod-setting"]["mir-automatic-productivity-action-apply"], apply)
            self.assertIn(apply, settings["mod-setting-description"]["mir-automatic-create-research"])
            self.assertEqual(settings["string-mod-setting"]["mir-adjust-vanilla-weapon-speed-techs-only-when-dedicated-tech-enabled"], coverage)

        # The real narrow European Portuguese Settings panel truncated the long tab label.
        portuguese = parse_cfg(LOCALE_ROOT / "pt-PT" / "mir-library.cfg")["mir-browser"]
        self.assertEqual(portuguese["settings-scope-research"], "Investigação")
        # Count labels must read correctly when the real filter returns one row, not only many.
        for language, settings_count, research_count in (
            ("en", "Setting groups: __1__", "Matching technologies: __1__"),
            ("pt-PT", "Grupos de configuração: __1__", "Tecnologias correspondentes: __1__"),
            ("pt-BR", "Grupos de configuração: __1__", "Tecnologias correspondentes: __1__"),
        ):
            browser = parse_cfg(LOCALE_ROOT / language / "mir-library.cfg")["mir-browser"]
            self.assertEqual(browser["settings-count"], settings_count)
            self.assertEqual(browser["count"], research_count)

    def test_all_locales_are_reviewed_and_identical_english_values_are_explicit(self) -> None:
        self.assertEqual(REVIEWED_COMPLETE_LOCALES,
                         {path.name for path in LOCALE_ROOT.iterdir() if path.is_dir() and path.name != "en"})
        language_neutral = {"science-ingredient", "availability-entry", "debug-versions"}
        shared_words = {
            "context-status": {"af", "da", "de", "fy-NL", "hr", "id", "nl", "no", "pt-BR", "sv-SE"},
            "filter-status": {"de"},
            "help": {"fy-NL"},
        }
        for name in ("mir-library.cfg", "more-infinite-research.cfg"):
            english = parse_cfg(LOCALE_ROOT / "en" / name)
            for language in sorted(REVIEWED_COMPLETE_LOCALES):
                current = parse_cfg(LOCALE_ROOT / language / name)
                for section, entries in english.items():
                    for key, value in entries.items():
                        if current.get(section, {}).get(key) != value:
                            continue
                        if section == "string-mod-setting" and re.fullmatch(r"[+-]?\d+(?:\.\d+)?%", value):
                            continue
                        if section == "mir-browser" and key in language_neutral:
                            continue
                        if name == "mir-library.cfg" and section == "mir-browser" and language in shared_words.get(key, set()):
                            continue
                        self.fail(f"Unreviewed English-identical value: {language} {name} [{section}] {key}")

    def test_parser_refuses_duplicate_or_conflicting_locale_keys(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate locale key"):
            parse_cfg_text("[technology-name]\nkey=first\nkey=second\n", "synthetic")
if __name__ == "__main__":
    unittest.main()
