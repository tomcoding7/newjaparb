import json
import urllib.parse
import os

# User's provided list of watch terms
raw_terms = [
  {"en": "Digimon", "jp": "デジモン"},
  {"en": "Chopper Figure", "jp": "チョッパー フィギュア"},
  {"en": "Kagurabachi vol 1", "jp": "カグラバチ 1巻"},
  {"en": "One Piece 1st ed", "jp": "ワンピース 初版"},
  {"en": "One Piece vol 1 1st", "jp": "ONE PIECE 1巻 初版"},
  {"en": "Super Smash Bros", "jp": "大乱闘スマッシュブラザーズ"},
  {"en": "Naruto cards", "jp": "ナルト カード"},
  {"en": "One Piece AR", "jp": "ワンピース AR"},
  {"en": "One Piece Cards", "jp": "ワンピース カード"},
  {"en": "Weekly Shonen Jump WJMP", "jp": "週刊少年ジャンプ 懸賞"},
  {"en": "DB 1ST Ed Manga", "jp": "ドラゴンボール 1巻 初版"},
  {"en": "JJK Vol 1 1st", "jp": "呪術廻戦 1巻 初版"},
  {"en": "BGS Manga", "jp": "BGS 漫画 鑑定"},
  {"en": "Naruto 1st ed", "jp": "NARUTO ナルト 1巻 初版"},
  {"en": "P 033 Luffy", "jp": "ルフィ P-033"},
  {"en": "One Piece Carddass", "jp": "ワンピース カードダス"},
  {"en": "WSJ Demon", "jp": "ジャンプ 鬼滅の刃 懸賞"},
  {"en": "WSJ Kagurabachi", "jp": "ジャンプ カグラバチ"},
  {"en": "Kagurabachi", "jp": "カグラバチ"},
  {"en": "Demon Slayer 1st", "jp": "鬼滅の刃 1巻 初版"},
  {"en": "Naruto Shonen Jump", "jp": "ナルト 少年ジャンプ 抽プレ"},
  {"en": "VJMP", "jp": "Vジャンプ 付録"},
  {"en": "Weekly JJK", "jp": "呪術廻戦 本誌 切り抜き"},
  {"en": "Dragon Ball 1st Edition", "jp": "ドラゴンボール 初版"},
  {"en": "One Piece", "jp": "ワンピース"},
  {"en": "Limit Over", "jp": "リミットオーバー"},
  {"en": "Naruto vol 1", "jp": "NARUTO 1巻"},
  {"en": "Neo Premium File 2", "jp": "ネオプレミアムファイル2"},
  {"en": "Figure", "jp": "フィギュア"},
  {"en": "Rush Duel", "jp": "ラッシュデュエル"},
  {"en": "Over Rush Pack", "jp": "オーバーラッシュパック"},
  {"en": "Dark Magician Girl", "jp": "ブラック・マジシャン・ガール"},
  {"en": "Magi Magician Girl", "jp": "マギマギ・マジシャン・ガール"},
  {"en": "Creator of Light", "jp": "創造神ホルアクティ"},
  {"en": "Kirby Nendoroid", "jp": "ねんどろいど カービィ"},
  {"en": "Nendoroid", "jp": "ねんどろいど"},
  {"en": "Dukemon", "jp": "デュークモン"},
  {"en": "Blue Eyes LOB", "jp": "青眼の白龍 初期"},
  {"en": "Pokemon Figure", "jp": "ポケモン フィギュア"},
  {"en": "Yu-Gi-Oh! Figures", "jp": "遊戯王 フィギュア"},
  {"en": "Dragon Ball Figures", "jp": "ドラゴンボール フィギュア"},
  {"en": "Yugioh starter", "jp": "遊戯王 スターターボックス"},
  {"en": "Ichiban Kuji", "jp": "一番くじ"},
  {"en": "Game Boy Color", "jp": "ゲームボーイカラー"},
  {"en": "Pokemon Starter Pack", "jp": "ポケモンカード スターターパック"},
  {"en": "V series cards", "jp": "Vジャンプ プロモ"},
  {"en": "Demon Slayer", "jp": "鬼滅の刃"},
  {"en": "Dragon Ball", "jp": "ドラゴンボール"},
  {"en": "DBZ Shikishi", "jp": "ドラゴンボール 色紙"},
  {"en": "Pokemon cards", "jp": "ポケモンカード"},
  {"en": "Weiss schwarz", "jp": "ヴァイスシュヴァルツ"},
  {"en": "Pokemon English", "jp": "英語 ポケモンカード"},
  {"en": "Pokemon Center Promo", "jp": "ポケモンセンター プロモ"},
  {"en": "Pokemon Box", "jp": "ポケモンカード 未開封BOX"},
  {"en": "Promo Pokemon cards", "jp": "ポケモンカード プロモ"},
  {"en": "Pokémon fan club", "jp": "ポケモンファンクラブ"},
  {"en": "Yugioh Ultimate", "jp": "遊戯王 レリーフ アルティメット"},
  {"en": "DBZ", "jp": "ドラゴンボールZ"},
  {"en": "Yugioh Bulk Sale", "jp": "遊戯王 引退 まとめ売り"},
  {"en": "Rayquaza", "jp": "レックウザ"},
  {"en": "Exodia", "jp": "封印されしエクゾディア"},
  {"en": "Nintendo NFS", "jp": "非売品 任天堂"},
  {"en": "Unused Walkman", "jp": "未使用 ウォークマン"},
  {"en": "labubu", "jp": "LABUBU ラブブ"},
  {"en": "Detective Pikachu", "jp": "名探偵ピカチュウ"},
  {"en": "Ash Greninja", "jp": "サトシゲッコウガ"},
  {"en": "Pokemon Neo", "jp": "ポケモンカード Neo"},
  {"en": "Hoopa 155", "jp": "フーパ 155/XY-P"},
  {"en": "Poncho Pikachu", "jp": "ポンチョを着たピカチュウ"},
  {"en": "Munch promos", "jp": "ムンク展 ポケモン"},
  {"en": "Sony Walkman", "jp": "ソニー ウォークマン"},
  {"en": "Ultraman", "jp": "ウルトラマン"},
  {"en": "Eevee", "jp": "イーブイ"},
  {"en": "Charizard Card", "jp": "リザードン ポケモンカード"},
  {"en": "Promo credits", "jp": "プロモカード"},
  {"en": "Unopened card", "jp": "未開封 パック 絶版"},
  {"en": "Limited edition fig", "jp": "限定 フィギュア"},
  {"en": "Pokemon stuffed toy", "jp": "ポケモン ぬいぐるみ"},
  {"en": "Dungeon dice", "jp": "ダンジョンダイスモンスターズ"},
  {"en": "solo leveling", "jp": "俺だけレベルアップな件"},
  {"en": "Jujutsu", "jp": "呪術廻戦"},
  {"en": "Kirby", "jp": "星のカービィ"},
  {"en": "Itajaga Dragon Ball", "jp": "ドラゴンボール イタジャガ"},
  {"en": "Pokémon", "jp": "ポケモン"},
  {"en": "Glassgreymon", "jp": "メタルグレイモン"},
  {"en": "Handbag", "jp": "ブランド ハンドバッグ"},
  {"en": "LV x", "jp": "ルイヴィトン ポケモンLV.X"},
  {"en": "Yu-Gi-Oh card protect", "jp": "遊戯王 公式 プロテクター スリーブ"},
  {"en": "Bandai Kid's Pokemon", "jp": "バンダイ ポケモンキッズ"},
  {"en": "Pokémon Carddass", "jp": "ポケモン カードダス"},
  {"en": "DBZ card", "jp": "ドラゴンボール カードダス"},
  {"en": "Games", "jp": "ゲームソフト"},
  {"en": "Dark Magician", "jp": "ブラック・マジシャン"},
  {"en": "Handkerchief", "jp": "ブランド ハンカチ"},
  {"en": "Nagaba Pokémon", "jp": "長場雄 ポケモン"},
  {"en": "Vjump", "jp": "Vジャンプ"},
  {"en": "Sneakers", "jp": "スニーカー 限定"},
  {"en": "Digimon cards", "jp": "デジモンカード"},
  {"en": "Bape", "jp": "A BATHING APE BAPE"},
  {"en": "Sonic hedgehog", "jp": "ソニック・ザ・ヘッジホッグ"},
  {"en": "Naruto card", "jp": "NARUTO カードゲーム"},
  {"en": "Lillie", "jp": "リーリエ SR"},
  {"en": "Unopened Yu-Gi-Oh!", "jp": "遊戯王 未開封 ボックス"},
  {"en": "Hoopa", "jp": "フーパ"},
  {"en": "Munch", "jp": "ムンク展"},
  {"en": "Yu-Gi-Oh! GB Bonus Card", "jp": "遊戯王 ゲーム特典カード"},
  {"en": "Magic: The Game", "jp": "マジックザギャザリング MTG"},
  {"en": "Black Magician", "jp": "ブラックマジシャン 初期"},
  {"en": "Yu-Gi-Oh! DM1", "jp": "遊戯王 デュエルモンスターズ 取扱注意"},
  {"en": "Amada Yu-Gi-Oh!", "jp": "アマダ 遊戯王 シール"},
  {"en": "Digimon Card", "jp": "旧デジモンカード"},
  {"en": "Pokémon Kids Cards", "jp": "ポケモンキッズ"},
  {"en": "Yu-Gi-Oh! Toei", "jp": "遊戯王 東映版"},
  {"en": "Yu-Gi-Oh! Bandai", "jp": "遊戯王 バンダイ版"},
  {"en": "Yu-Gi-Oh! Asia", "jp": "遊戯王 アジア"},
  {"en": "Yu-Gi-Oh! Dungeon", "jp": "遊戯王 DDM"},
  {"en": "Blue-Eyes White Dragon", "jp": "青眼の白龍"},
  {"en": "Pokémon Card Starter", "jp": "ポケモンカード 初代 スターター"},
  {"en": "Yu-Gi-Oh! English", "jp": "遊戯王 英語 "},
  {"en": "Dragon Ball cards", "jp": "ドラゴンボール  カード 育成"},
  {"en": "Yu-Gi-Oh! Dungeon Dice Monsters", "jp": "ダンジョンダイスモンスターズ フィギュア"},
  {"en": "Pokemon stickers", "jp": "ポケモン シール烈伝"}
]

def update_search_terms():
    converted = []
    for item in raw_terms:
        query = item["jp"]
        # Generate clean URL
        encoded = urllib.parse.quote(query)
        buyee_url = f"https://buyee.jp/item/search/query/{encoded}/?translationType=1"
        
        converted.append({
            "english_label": item["en"],
            "japanese_query": query,
            "buyee_url": buyee_url,
            "params": {
                "translationType": "1"
            }
        })
        
    target_file = "search_terms.json"
    with open(target_file, "w", encoding="utf-8") as f:
        json.dump(converted, f, indent=2, ensure_ascii=False)
        
    print(f"[+] Successfully converted and updated {len(converted)} terms in {target_file}.")

if __name__ == "__main__":
    update_search_terms()
