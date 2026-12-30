#!/usr/bin/env python3
"""phonewallpaper Play listings + regional prices (omar2-audit #27).
Modes: inspect (read-only), apply (localize listings + reprice stale regions, explicit send), verify (read-only assert).
Play only; never touches Apple/RevenueCat."""
import base64, copy, json, os, sys, time, urllib.error, urllib.parse, urllib.request
PKG="com.roidnet.phonewallpaper"
MODE=os.environ.get("MODE","inspect")
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def token():
    errs=[]
    for n in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON","FIREBASE_SA_JSON","PLAY_SA_JSON"):
        raw=os.environ.get(n,"").strip()
        if not raw: continue
        try:
            try: sa=json.loads(raw)
            except Exception: sa=json.loads(base64.b64decode(raw))
            now=int(time.time())
            h=b64u(json.dumps({"alg":"RS256","typ":"JWT"}).encode())
            c=b64u(json.dumps({"iss":sa["client_email"],"scope":"https://www.googleapis.com/auth/androidpublisher","aud":"https://oauth2.googleapis.com/token","iat":now,"exp":now+3600}).encode())
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding
            pk=sa["private_key"].replace("\\n","\n")
            k=serialization.load_pem_private_key(pk.encode(),password=None)
            sig=k.sign(f"{h}.{c}".encode(),padding.PKCS1v15(),hashes.SHA256())
            body=urllib.parse.urlencode({"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer","assertion":f"{h}.{c}.{b64u(sig)}"}).encode()
            with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token",data=body,method="POST"),timeout=60) as r:
                print("PLAY_SA_FROM",n); return json.loads(r.read())["access_token"]
        except urllib.error.HTTPError as e:
            errs.append((n,e.code,e.read().decode(errors="replace")[:300]))
        except Exception as e:
            errs.append((n,type(e).__name__,str(e)[:300]))
    raise SystemExit(f"SA token failed {errs}")
T=token(); B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def http(m,url,body=None):
    req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,method=m,headers={"Authorization":f"Bearer {T}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            p=r.read().decode(); return r.status,json.loads(p or "{}")
    except urllib.error.HTTPError as e:
        p=e.read().decode(errors="replace")
        try: return e.code,json.loads(p)
        except Exception: return e.code,{"raw":p[:1200]}
def val(m): return float(m.get("units",0))+m.get("nanos",0)/1e9
def money(v,cur="USD"):
    u=int(v); n=int(round((v-u)*1e9)); return {"currencyCode":cur,"units":str(u),"nanos":n}
def fmt(m): return f"{m.get('currencyCode')} {val(m):.2f}"

def read_state(tag):
    st,ed=http("POST",f"{B}/edits",{}); assert st==200,ed; eid=ed["id"]
    try:
        st,det=http("GET",f"{B}/edits/{eid}/details"); print(tag,"DETAILS",st,json.dumps(det)[:600])
        st,ls=http("GET",f"{B}/edits/{eid}/listings"); assert st==200,ls
        listings=ls.get("listings",[])
        print(tag,"LISTINGS",len(listings))
        titles={}; shorts={}
        for l in listings:
            titles.setdefault(l.get("title"),[]).append(l["language"])
            shorts.setdefault(l.get("shortDescription"),[]).append(l["language"])
            print(tag,"LANG",l["language"],"title=",repr(l.get("title")),"shortlen",len(l.get("shortDescription") or ""),"fulllen",len(l.get("fullDescription") or ""))
        print(tag,"DISTINCT_TITLES",len(titles),[(t,len(v)) for t,v in titles.items()])
        print(tag,"DISTINCT_SHORTS",len(shorts),[len(v) for v in shorts.values()])
        for l in listings:
            if l["language"] in ("en-US","ar","tr-TR"):
                print(tag,"FULL",l["language"],repr(l.get("shortDescription")))
                print(tag,"FULLDESC",l["language"],repr((l.get("fullDescription") or "")[:2500]))
        st,tr=http("GET",f"{B}/edits/{eid}/tracks/production"); print(tag,"TRACK",st,json.dumps(tr)[:900])
        return listings,det
    finally:
        http("DELETE",f"{B}/edits/{eid}")

def read_products(tag):
    st,subs=http("GET",f"{B}/subscriptions?pageSize=50"); print(tag,"SUBS",st)
    out={}
    for s in subs.get("subscriptions",[]):
        pid=s["productId"]; out[pid]=s
        for bp in s.get("basePlans",[]):
            cfgs=(bp.get("regionalConfigs") or [])
            pick={c["regionCode"]:c.get("price") for c in cfgs if c["regionCode"] in ("US","TR","SA","EG","AE")}
            print(tag,"SUB",pid,bp.get("basePlanId"),bp.get("state"),"regions",len(cfgs),{k:fmt(v) for k,v in pick.items() if v})
    st,ots=http("GET",f"{B}/oneTimeProducts?pageSize=50"); print(tag,"ONETIME",st)
    for s in ots.get("oneTimeProducts",[]):
        pid=s["productId"]; out[pid]=s
        for po in s.get("purchaseOptions",[]):
            cfgs=po.get("regionalPricingAndAvailabilityConfigs",[])
            pick={c["regionCode"]:c.get("price") for c in cfgs if c["regionCode"] in ("US","TR","SA","EG","AE")}
            print(tag,"OTP",pid,po.get("purchaseOptionId"),po.get("state"),"regions",len(cfgs),{k:fmt(v) for k,v in pick.items() if v})
    return out

# --- localized listings data appended below ---

# -*- coding: utf-8 -*-
# Localized Play listings for phonewallpaper (27 previously duplicated-English locales).
# Each: title (<=30), short (<=80), and full-description strings.
# Keys: head, intro, cats(list5), cathead, catpara, feats(list4), dlhead, dlpara,
#       newhead, newpara, premhead, prempara, simplehead, simplepara, priv, terms, support
L = {
"tr-TR": dict(title="Lüks Telefon Duvar Kağıtları", short="İslami, kalp, çiçek ve koyu duvar kağıtları ana ve kilit ekranı için.",
 head="Lüks Telefon Duvar Kağıtları 4K - Telefonunuz İçin Zarif Duvar Kağıtları",
 intro="Basit ve kolay bir uygulamada lüks duvar kağıtlarıyla telefonunuza zarif yeni bir görünüm verin. Güzel telefon duvar kağıtlarını kategoriye göre inceleyin, her birini tam ekran önizleyin, sonra sevdiğinizi indirin, kaydedin ve ayarlayın.",
 cats=["İslami ve Ramazan duvar kağıtları","Kalpler, güller ve çiçekler","Sakin bir ekran için koyu ve siyah duvar kağıtları","Doğa, harfler ve ülkeler","Renge göre duvar kağıtları, tarzınızı hızlı bulun"],
 cathead="Her Zevke Uygun Duvar Kağıdı Kategorileri",
 catpara="Büyük kartlarla net kategorileri keşfedin: İslami, Ramazan, camiler, kalpler, çiçekler, renkler, koyu, harfler, doğa ve ülkeler. Bir kategori açın, duvar kağıtları arasında kaydırın ve kaydetmeden önce tam ekran veya telefon çerçevesi içinde görmek için dokunun.",
 feats=["Duvar kağıtlarını tam ekran önizleyin","İnsanların sevdiği trend duvar kağıtlarını görün","Kalp simgesiyle favorileri işaretleyin","Bir duvar kağıdını arkadaşlarınızla paylaşın"],
 dlhead="Anında İndirin, Kaydedin ve Ayarlayın",
 dlpara="Bir duvar kağıdını indirmek basittir: açın, indir'e dokunun, galerinize kaydedin ve ana ekran veya kilit ekranı duvar kağıdı olarak ayarlayın. Favorileriniz cihazınızda tek yerde kalır, böylece taze bir görünüm istediğinizde duvar kağıdınızı değiştirebilirsiniz.",
 newhead="Güncellemelerle Yeni Duvar Kağıtları",
 newpara="Zamanla yeni duvar kağıtları eklenir ve kategoriler uygulama güncellemeleriyle büyür. Telefonunuz için yeni İslami, kalp, çiçek, koyu ve doğa duvar kağıtlarını keşfetmek için geri gelin.",
 premhead="Premium Duvar Kağıtları",
 prempara="Ücretsiz duvar kağıtları hesap olmadan hemen açıktır. Aylık veya yıllık Premium abonelik tüm premium duvar kağıtlarının kilidini açar. Önceki bir satın almayı Ayarlar'dan geri yükleyebilirsiniz.",
 simplehead="Basit ve Güzel",
 simplepara="Büyük net düğmeler, sakin koyu bir tema ve tek uygulamada Arapça ve İngilizce. Lüks Telefon Duvar Kağıtları 4K günlük kullanım için yapıldı: sevdiğiniz bir duvar kağıdını bulun, indirin, kaydedin ve anında ayarlayın.",
 priv="Gizlilik Politikası", terms="Kullanım Şartları", support="Destek ve sorular için"),
"de-DE": dict(title="Luxus Handy Wallpaper 4K", short="Islamische, Herzen, Blumen und dunkle Wallpaper für Start- und Sperrbildschirm.",
 head="Luxus Handy Wallpaper 4K - Elegante Wallpaper für Ihr Handy",
 intro="Geben Sie Ihrem Handy mit Luxus-Wallpapers in einer einfachen App einen eleganten neuen Look. Stöbern Sie schöne Handy-Wallpaper nach Kategorie, sehen Sie jedes im Vollbild an und laden Sie dann Ihr Lieblingsbild herunter, speichern und stellen Sie es ein.",
 cats=["Islamische und Ramadan Wallpaper","Herzen, Rosen und Blumen","Dunkle und schwarze Wallpaper für einen ruhigen Bildschirm","Natur, Buchstaben und Länder","Wallpaper nach Farbe, finden Sie Ihren Stil schnell"],
 cathead="Wallpaper-Kategorien für jeden Geschmack",
 catpara="Entdecken Sie klare Kategorien mit großen Karten: Islamisch, Ramadan, Moscheen, Herzen, Blumen, Farben, Dunkel, Buchstaben, Natur und Länder. Öffnen Sie eine Kategorie, scrollen Sie durch die Wallpaper und tippen Sie auf eines, um es im Vollbild oder in einem Handyrahmen zu sehen, bevor Sie es speichern.",
 feats=["Wallpaper im Vollbild ansehen","Trendige Wallpaper sehen, die andere lieben","Favoriten mit dem Herz markieren","Ein Wallpaper mit Freunden teilen"],
 dlhead="In Momenten herunterladen, speichern und einstellen",
 dlpara="Ein Wallpaper herunterzuladen ist einfach: öffnen, auf Herunterladen tippen, in der Galerie speichern und als Start- oder Sperrbildschirm einstellen. Ihre Favoriten bleiben an einem Ort auf Ihrem Gerät, so können Sie Ihr Wallpaper ändern, wann immer Sie einen frischen Look möchten.",
 newhead="Neue Wallpaper mit Updates",
 newpara="Mit der Zeit kommen neue Wallpaper hinzu und Kategorien wachsen mit App-Updates. Kommen Sie zurück und entdecken Sie neue islamische, Herzen-, Blumen-, dunkle und Natur-Wallpaper für Ihr Handy.",
 premhead="Premium Wallpaper",
 prempara="Kostenlose Wallpaper sind sofort offen, ohne Konto. Ein monatliches oder jährliches Premium-Abo schaltet alle Premium-Wallpaper frei. Einen früheren Kauf können Sie in den Einstellungen wiederherstellen.",
 simplehead="Einfach und schön",
 simplepara="Große klare Schaltflächen, ein ruhiges dunkles Design und Arabisch und Englisch in einer App. Luxus Handy Wallpaper 4K ist für den Alltag gemacht: Finden Sie ein Wallpaper, das Sie lieben, laden Sie es herunter, speichern und stellen Sie es in Momenten ein.",
 priv="Datenschutz", terms="Nutzungsbedingungen", support="Für Support und Fragen"),
"fr-FR": dict(title="Fonds d'écran Luxe 4K", short="Fonds islamiques, cœurs, fleurs et sombres pour écran d'accueil et verrouillé.",
 head="Fonds d'écran Luxe 4K - Fonds élégants pour votre téléphone",
 intro="Donnez à votre téléphone un nouveau look élégant avec des fonds d'écran de luxe dans une application simple et facile. Parcourez de beaux fonds par catégorie, prévisualisez chacun en plein écran, puis téléchargez, enregistrez et définissez celui que vous aimez.",
 cats=["Fonds islamiques et Ramadan","Cœurs, roses et fleurs","Fonds sombres et noirs pour un écran calme","Nature, lettres et pays","Fonds par couleur, trouvez vite votre style"],
 cathead="Des catégories de fonds pour tous les goûts",
 catpara="Explorez des catégories claires avec de grandes cartes : islamique, Ramadan, mosquées, cœurs, fleurs, couleurs, sombre, lettres, nature et pays. Ouvrez une catégorie, faites défiler les fonds et touchez-en un pour le voir en plein écran ou dans un cadre de téléphone avant de l'enregistrer.",
 feats=["Prévisualiser les fonds en plein écran","Voir les fonds tendance que les gens aiment","Marquer les favoris avec le cœur","Partager un fond avec des amis"],
 dlhead="Téléchargez, enregistrez et définissez en un instant",
 dlpara="Télécharger un fond est simple : ouvrez-le, touchez télécharger, enregistrez-le dans votre galerie et définissez-le comme fond d'écran d'accueil ou verrouillé. Vos favoris restent au même endroit sur votre appareil, pour changer de fond quand vous voulez un look frais.",
 newhead="Nouveaux fonds avec les mises à jour",
 newpara="De nouveaux fonds sont ajoutés au fil du temps et les catégories grandissent avec les mises à jour. Revenez découvrir de nouveaux fonds islamiques, cœurs, fleurs, sombres et nature pour votre téléphone.",
 premhead="Fonds Premium",
 prempara="Les fonds gratuits sont ouverts tout de suite, sans compte. Un abonnement Premium mensuel ou annuel débloque tous les fonds premium. Vous pouvez restaurer un achat précédent depuis les Réglages.",
 simplehead="Simple et beau",
 simplepara="De grands boutons clairs, un thème sombre et calme, et l'arabe et l'anglais dans une seule application. Fonds d'écran Luxe 4K est fait pour tous les jours : trouvez un fond que vous aimez, téléchargez-le, enregistrez-le et définissez-le en un instant.",
 priv="Politique de confidentialité", terms="Conditions d'utilisation", support="Pour le support et les questions"),
"es-ES": dict(title="Fondos de Pantalla Lujo 4K", short="Fondos islámicos, corazones, flores y oscuros para inicio y bloqueo.",
 head="Fondos de Pantalla Lujo 4K - Fondos elegantes para tu teléfono",
 intro="Dale a tu teléfono un aspecto nuevo y elegante con fondos de lujo en una aplicación simple y fácil. Explora bonitos fondos por categoría, mira cada uno en pantalla completa y luego descarga, guarda y establece el que te guste.",
 cats=["Fondos islámicos y de Ramadán","Corazones, rosas y flores","Fondos oscuros y negros para una pantalla tranquila","Naturaleza, letras y países","Fondos por color, encuentra tu estilo rápido"],
 cathead="Categorías de fondos para cada gusto",
 catpara="Explora categorías claras con tarjetas grandes: islámico, Ramadán, mezquitas, corazones, flores, colores, oscuro, letras, naturaleza y países. Abre una categoría, desplázate por los fondos y toca uno para verlo en pantalla completa o dentro de un marco de teléfono antes de guardarlo.",
 feats=["Ver fondos en pantalla completa","Ver fondos en tendencia que la gente ama","Marcar favoritos con el corazón","Compartir un fondo con amigos"],
 dlhead="Descarga, guarda y establece en momentos",
 dlpara="Descargar un fondo es simple: ábrelo, toca descargar, guárdalo en tu galería y establécelo como fondo de inicio o de bloqueo. Tus favoritos quedan en un solo lugar en tu dispositivo, así puedes cambiar tu fondo cuando quieras un aspecto nuevo.",
 newhead="Nuevos fondos con actualizaciones",
 newpara="Se añaden nuevos fondos con el tiempo y las categorías crecen con las actualizaciones. Vuelve para descubrir nuevos fondos islámicos, de corazones, flores, oscuros y de naturaleza para tu teléfono.",
 premhead="Fondos Premium",
 prempara="Los fondos gratuitos están abiertos de inmediato, sin cuenta. Una suscripción Premium mensual o anual desbloquea todos los fondos premium. Puedes restaurar una compra anterior desde Ajustes.",
 simplehead="Simple y bonito",
 simplepara="Botones grandes y claros, un tema oscuro y tranquilo, y árabe e inglés en una sola aplicación. Fondos de Pantalla Lujo 4K está hecho para cada día: encuentra un fondo que ames, descárgalo, guárdalo y establécelo en momentos.",
 priv="Política de privacidad", terms="Términos de uso", support="Para soporte y consultas"),
"es-419": dict(title="Fondos de Pantalla Lujo 4K", short="Fondos islámicos, corazones, flores y oscuros para inicio y bloqueo.",
 head="Fondos de Pantalla Lujo 4K - Fondos elegantes para tu celular",
 intro="Dale a tu celular un aspecto nuevo y elegante con fondos de lujo en una aplicación simple y fácil. Explora bonitos fondos por categoría, mira cada uno en pantalla completa y luego descarga, guarda y establece el que te guste.",
 cats=["Fondos islámicos y de Ramadán","Corazones, rosas y flores","Fondos oscuros y negros para una pantalla tranquila","Naturaleza, letras y países","Fondos por color, encuentra tu estilo rápido"],
 cathead="Categorías de fondos para cada gusto",
 catpara="Explora categorías claras con tarjetas grandes: islámico, Ramadán, mezquitas, corazones, flores, colores, oscuro, letras, naturaleza y países. Abre una categoría, desplázate por los fondos y toca uno para verlo en pantalla completa o dentro de un marco de celular antes de guardarlo.",
 feats=["Ver fondos en pantalla completa","Ver fondos en tendencia que la gente ama","Marcar favoritos con el corazón","Compartir un fondo con amigos"],
 dlhead="Descarga, guarda y establece en momentos",
 dlpara="Descargar un fondo es simple: ábrelo, toca descargar, guárdalo en tu galería y establécelo como fondo de inicio o de bloqueo. Tus favoritos quedan en un solo lugar en tu dispositivo, así puedes cambiar tu fondo cuando quieras un aspecto nuevo.",
 newhead="Nuevos fondos con actualizaciones",
 newpara="Se añaden nuevos fondos con el tiempo y las categorías crecen con las actualizaciones. Vuelve para descubrir nuevos fondos islámicos, de corazones, flores, oscuros y de naturaleza para tu celular.",
 premhead="Fondos Premium",
 prempara="Los fondos gratuitos están abiertos de inmediato, sin cuenta. Una suscripción Premium mensual o anual desbloquea todos los fondos premium. Puedes restaurar una compra anterior desde Ajustes.",
 simplehead="Simple y bonito",
 simplepara="Botones grandes y claros, un tema oscuro y tranquilo, y árabe e inglés en una sola aplicación. Fondos de Pantalla Lujo 4K está hecho para cada día: encuentra un fondo que ames, descárgalo, guárdalo y establécelo en momentos.",
 priv="Política de privacidad", terms="Términos de uso", support="Para soporte y consultas"),
"pt-BR": dict(title="Papéis de Parede Luxo 4K", short="Papéis islâmicos, corações, flores e escuros para início e bloqueio.",
 head="Papéis de Parede Luxo 4K - Papéis elegantes para seu celular",
 intro="Dê ao seu celular um visual novo e elegante com papéis de parede de luxo em um aplicativo simples e fácil. Explore belos papéis por categoria, veja cada um em tela cheia e depois baixe, salve e defina o que você amar.",
 cats=["Papéis islâmicos e do Ramadã","Corações, rosas e flores","Papéis escuros e pretos para uma tela calma","Natureza, letras e países","Papéis por cor, encontre seu estilo rápido"],
 cathead="Categorias de papéis para cada gosto",
 catpara="Explore categorias claras com cartões grandes: islâmico, Ramadã, mesquitas, corações, flores, cores, escuro, letras, natureza e países. Abra uma categoria, role pelos papéis e toque em um para vê-lo em tela cheia ou dentro de uma moldura de celular antes de salvar.",
 feats=["Ver papéis em tela cheia","Ver papéis em alta que as pessoas amam","Marcar favoritos com o coração","Compartilhar um papel com amigos"],
 dlhead="Baixe, salve e defina em momentos",
 dlpara="Baixar um papel é simples: abra, toque em baixar, salve na sua galeria e defina como papel da tela inicial ou de bloqueio. Seus favoritos ficam em um só lugar no seu aparelho, assim você pode trocar de papel quando quiser um visual novo.",
 newhead="Novos papéis com atualizações",
 newpara="Novos papéis são adicionados com o tempo e as categorias crescem com as atualizações. Volte para descobrir novos papéis islâmicos, de corações, flores, escuros e de natureza para seu celular.",
 premhead="Papéis Premium",
 prempara="Os papéis gratuitos estão abertos de imediato, sem conta. Uma assinatura Premium mensal ou anual desbloqueia todos os papéis premium. Você pode restaurar uma compra anterior em Ajustes.",
 simplehead="Simples e bonito",
 simplepara="Botões grandes e claros, um tema escuro e calmo, e árabe e inglês em um só aplicativo. Papéis de Parede Luxo 4K foi feito para o dia a dia: encontre um papel que você ame, baixe, salve e defina em momentos.",
 priv="Política de privacidade", terms="Termos de uso", support="Para suporte e dúvidas"),
"it-IT": dict(title="Sfondi Telefono Lusso 4K", short="Sfondi islamici, cuori, fiori e scuri per home e blocco schermo.",
 head="Sfondi Telefono Lusso 4K - Sfondi eleganti per il tuo telefono",
 intro="Dai al tuo telefono un nuovo look elegante con sfondi di lusso in un'app semplice e facile. Sfoglia bei sfondi per categoria, guarda ognuno a schermo intero, poi scarica, salva e imposta quello che ami.",
 cats=["Sfondi islamici e Ramadan","Cuori, rose e fiori","Sfondi scuri e neri per uno schermo calmo","Natura, lettere e paesi","Sfondi per colore, trova subito il tuo stile"],
 cathead="Categorie di sfondi per ogni gusto",
 catpara="Esplora categorie chiare con grandi schede: islamico, Ramadan, moschee, cuori, fiori, colori, scuro, lettere, natura e paesi. Apri una categoria, scorri gli sfondi e toccane uno per vederlo a schermo intero o in una cornice di telefono prima di salvarlo.",
 feats=["Vedi gli sfondi a schermo intero","Vedi gli sfondi di tendenza amati dalle persone","Segna i preferiti con il cuore","Condividi uno sfondo con gli amici"],
 dlhead="Scarica, salva e imposta in pochi istanti",
 dlpara="Scaricare uno sfondo è semplice: aprilo, tocca scarica, salvalo nella galleria e impostalo come sfondo home o di blocco. I tuoi preferiti restano in un unico posto sul dispositivo, così puoi cambiare sfondo quando vuoi un look nuovo.",
 newhead="Nuovi sfondi con gli aggiornamenti",
 newpara="Nuovi sfondi vengono aggiunti nel tempo e le categorie crescono con gli aggiornamenti. Torna a scoprire nuovi sfondi islamici, cuori, fiori, scuri e natura per il tuo telefono.",
 premhead="Sfondi Premium",
 prempara="Gli sfondi gratuiti sono aperti subito, senza account. Un abbonamento Premium mensile o annuale sblocca tutti gli sfondi premium. Puoi ripristinare un acquisto precedente dalle Impostazioni.",
 simplehead="Semplice e bello",
 simplepara="Pulsanti grandi e chiari, un tema scuro e calmo, e arabo e inglese in una sola app. Sfondi Telefono Lusso 4K è fatto per ogni giorno: trova uno sfondo che ami, scaricalo, salvalo e impostalo in pochi istanti.",
 priv="Informativa sulla privacy", terms="Termini di utilizzo", support="Per supporto e domande"),
"nl-NL": dict(title="Luxe Telefoon Achtergronden", short="Islamitische, harten, bloemen en donkere achtergronden voor start en slot.",
 head="Luxe Telefoon Achtergronden 4K - Elegante achtergronden voor je telefoon",
 intro="Geef je telefoon een elegante nieuwe look met luxe achtergronden in een eenvoudige app. Blader door mooie achtergronden per categorie, bekijk elk op volledig scherm en download, bewaar en stel daarna je favoriet in.",
 cats=["Islamitische en Ramadan achtergronden","Harten, rozen en bloemen","Donkere en zwarte achtergronden voor een rustig scherm","Natuur, letters en landen","Achtergronden op kleur, vind snel je stijl"],
 cathead="Achtergrondcategorieën voor elke smaak",
 catpara="Ontdek duidelijke categorieën met grote kaarten: islamitisch, Ramadan, moskeeën, harten, bloemen, kleuren, donker, letters, natuur en landen. Open een categorie, scroll door de achtergronden en tik op een om hem op volledig scherm of in een telefoonframe te zien voordat je hem bewaart.",
 feats=["Bekijk achtergronden op volledig scherm","Zie trending achtergronden die mensen mooi vinden","Markeer favorieten met het hart","Deel een achtergrond met vrienden"],
 dlhead="Download, bewaar en stel in binnen momenten",
 dlpara="Een achtergrond downloaden is eenvoudig: open hem, tik op downloaden, bewaar hem in je galerij en stel hem in als start- of slotachtergrond. Je favorieten blijven op een plek op je apparaat, zodat je van achtergrond kunt wisselen wanneer je een frisse look wilt.",
 newhead="Nieuwe achtergronden met updates",
 newpara="Er komen in de loop van de tijd nieuwe achtergronden bij en categorieën groeien met app-updates. Kom terug om nieuwe islamitische, harten-, bloemen-, donkere en natuurachtergronden voor je telefoon te ontdekken.",
 premhead="Premium achtergronden",
 prempara="Gratis achtergronden zijn meteen open, zonder account. Een maandelijks of jaarlijks Premium-abonnement ontgrendelt alle premium achtergronden. Je kunt een eerdere aankoop herstellen via Instellingen.",
 simplehead="Eenvoudig en mooi",
 simplepara="Grote duidelijke knoppen, een rustig donker thema en Arabisch en Engels in een app. Luxe Telefoon Achtergronden 4K is gemaakt voor elke dag: vind een achtergrond die je mooi vindt, download, bewaar en stel hem in binnen momenten.",
 priv="Privacybeleid", terms="Gebruiksvoorwaarden", support="Voor ondersteuning en vragen"),
"ru-RU": dict(title="Роскошные Обои 4K", short="Исламские, сердца, цветы и тёмные обои для главного экрана и блокировки.",
 head="Роскошные Обои 4K - Элегантные обои для вашего телефона",
 intro="Придайте телефону элегантный новый вид с роскошными обоями в простом и лёгком приложении. Просматривайте красивые обои по категориям, смотрите каждые на весь экран, затем скачивайте, сохраняйте и устанавливайте те, что любите.",
 cats=["Исламские обои и Рамадан","Сердца, розы и цветы","Тёмные и чёрные обои для спокойного экрана","Природа, буквы и страны","Обои по цвету, быстро найдите свой стиль"],
 cathead="Категории обоев на любой вкус",
 catpara="Изучайте понятные категории с большими карточками: исламские, Рамадан, мечети, сердца, цветы, цвета, тёмные, буквы, природа и страны. Откройте категорию, листайте обои и коснитесь одних, чтобы увидеть их на весь экран или в рамке телефона перед сохранением.",
 feats=["Смотреть обои на весь экран","Видеть популярные обои, которые любят люди","Отмечать избранное сердцем","Делиться обоями с друзьями"],
 dlhead="Скачивайте, сохраняйте и устанавливайте за мгновения",
 dlpara="Скачать обои просто: откройте их, коснитесь загрузки, сохраните в галерею и установите как обои главного экрана или блокировки. Избранное остаётся в одном месте на устройстве, поэтому вы можете менять обои, когда захотите свежий вид.",
 newhead="Новые обои с обновлениями",
 newpara="Со временем добавляются новые обои, а категории растут с обновлениями приложения. Возвращайтесь, чтобы открыть новые исламские обои, сердца, цветы, тёмные и природу для вашего телефона.",
 premhead="Премиум обои",
 prempara="Бесплатные обои открыты сразу, без аккаунта. Ежемесячная или ежегодная подписка Premium открывает все премиум обои. Предыдущую покупку можно восстановить в Настройках.",
 simplehead="Просто и красиво",
 simplepara="Большие понятные кнопки, спокойная тёмная тема, арабский и английский в одном приложении. Роскошные Обои 4K созданы для каждого дня: найдите обои, которые любите, скачайте, сохраните и установите за мгновения.",
 priv="Политика конфиденциальности", terms="Условия использования", support="Для поддержки и вопросов"),
"uk": dict(title="Розкішні Шпалери 4K", short="Ісламські, серця, квіти й темні шпалери для головного екрана і блокування.",
 head="Розкішні Шпалери 4K - Елегантні шпалери для вашого телефона",
 intro="Надайте телефону елегантний новий вигляд із розкішними шпалерами у простому й легкому застосунку. Переглядайте красиві шпалери за категоріями, дивіться кожні на весь екран, потім завантажуйте, зберігайте й встановлюйте ті, що любите.",
 cats=["Ісламські шпалери і Рамадан","Серця, троянди і квіти","Темні й чорні шпалери для спокійного екрана","Природа, літери і країни","Шпалери за кольором, швидко знайдіть свій стиль"],
 cathead="Категорії шпалер на будь-який смак",
 catpara="Вивчайте зрозумілі категорії з великими картками: ісламські, Рамадан, мечеті, серця, квіти, кольори, темні, літери, природа і країни. Відкрийте категорію, гортайте шпалери й торкніться одних, щоб побачити їх на весь екран або в рамці телефона перед збереженням.",
 feats=["Дивитися шпалери на весь екран","Бачити популярні шпалери, які люблять люди","Позначати обране серцем","Ділитися шпалерами з друзями"],
 dlhead="Завантажуйте, зберігайте й встановлюйте за мить",
 dlpara="Завантажити шпалери просто: відкрийте їх, торкніться завантаження, збережіть у галерею й встановіть як шпалери головного екрана або блокування. Обране лишається в одному місці на пристрої, тож ви можете змінювати шпалери, коли захочете свіжий вигляд.",
 newhead="Нові шпалери з оновленнями",
 newpara="З часом додаються нові шпалери, а категорії зростають з оновленнями застосунку. Повертайтеся, щоб відкрити нові ісламські шпалери, серця, квіти, темні й природу для вашого телефона.",
 premhead="Преміум шпалери",
 prempara="Безкоштовні шпалери відкриті одразу, без акаунта. Щомісячна або щорічна підписка Premium відкриває всі преміум шпалери. Попередню покупку можна відновити в Налаштуваннях.",
 simplehead="Просто і красиво",
 simplepara="Великі зрозумілі кнопки, спокійна темна тема, арабська й англійська в одному застосунку. Розкішні Шпалери 4K створені для кожного дня: знайдіть шпалери, які любите, завантажте, збережіть і встановіть за мить.",
 priv="Політика конфіденційності", terms="Умови використання", support="Для підтримки і запитань"),
"pl-PL": dict(title="Luksusowe Tapety 4K", short="Islamskie, serca, kwiaty i ciemne tapety na ekran główny i blokady.",
 head="Luksusowe Tapety 4K - Eleganckie tapety na Twój telefon",
 intro="Nadaj telefonowi elegancki nowy wygląd dzięki luksusowym tapetom w prostej i łatwej aplikacji. Przeglądaj piękne tapety według kategorii, oglądaj każdą na pełnym ekranie, a potem pobierz, zapisz i ustaw tę, którą kochasz.",
 cats=["Tapety islamskie i Ramadan","Serca, róże i kwiaty","Ciemne i czarne tapety na spokojny ekran","Natura, litery i kraje","Tapety według koloru, szybko znajdź swój styl"],
 cathead="Kategorie tapet na każdy gust",
 catpara="Odkrywaj jasne kategorie z dużymi kartami: islamskie, Ramadan, meczety, serca, kwiaty, kolory, ciemne, litery, natura i kraje. Otwórz kategorię, przewijaj tapety i dotknij jednej, aby zobaczyć ją na pełnym ekranie lub w ramce telefonu przed zapisaniem.",
 feats=["Oglądaj tapety na pełnym ekranie","Zobacz popularne tapety, które ludzie kochają","Oznaczaj ulubione sercem","Udostępnij tapetę znajomym"],
 dlhead="Pobieraj, zapisuj i ustawiaj w kilka chwil",
 dlpara="Pobranie tapety jest proste: otwórz ją, dotknij pobierania, zapisz w galerii i ustaw jako tapetę ekranu głównego lub blokady. Ulubione zostają w jednym miejscu na urządzeniu, więc możesz zmienić tapetę, gdy chcesz świeży wygląd.",
 newhead="Nowe tapety z aktualizacjami",
 newpara="Z czasem dodawane są nowe tapety, a kategorie rosną z aktualizacjami aplikacji. Wróć, aby odkryć nowe tapety islamskie, serca, kwiaty, ciemne i naturę na Twój telefon.",
 premhead="Tapety Premium",
 prempara="Darmowe tapety są otwarte od razu, bez konta. Miesięczna lub roczna subskrypcja Premium odblokowuje wszystkie tapety premium. Poprzedni zakup możesz przywrócić w Ustawieniach.",
 simplehead="Prosto i pięknie",
 simplepara="Duże jasne przyciski, spokojny ciemny motyw oraz arabski i angielski w jednej aplikacji. Luksusowe Tapety 4K są na co dzień: znajdź tapetę, którą kochasz, pobierz, zapisz i ustaw w kilka chwil.",
 priv="Polityka prywatności", terms="Warunki użytkowania", support="Wsparcie i pytania"),
"cs-CZ": dict(title="Luxusní Tapety 4K", short="Islámské, srdce, květiny a tmavé tapety pro domovskou a zamykací obrazovku.",
 head="Luxusní Tapety 4K - Elegantní tapety pro váš telefon",
 intro="Dejte svému telefonu elegantní nový vzhled s luxusními tapetami v jednoduché aplikaci. Procházejte krásné tapety podle kategorií, prohlédněte si každou na celou obrazovku a pak stáhněte, uložte a nastavte tu, kterou máte rádi.",
 cats=["Islámské tapety a Ramadán","Srdce, růže a květiny","Tmavé a černé tapety pro klidnou obrazovku","Příroda, písmena a země","Tapety podle barvy, rychle najděte svůj styl"],
 cathead="Kategorie tapet pro každý vkus",
 catpara="Prozkoumejte jasné kategorie s velkými kartami: islámské, Ramadán, mešity, srdce, květiny, barvy, tmavé, písmena, příroda a země. Otevřete kategorii, procházejte tapety a klepněte na jednu, abyste ji před uložením viděli na celou obrazovku nebo v rámečku telefonu.",
 feats=["Prohlížejte tapety na celou obrazovku","Podívejte se na trendy tapety, které lidé milují","Označte oblíbené srdcem","Sdílejte tapetu s přáteli"],
 dlhead="Stahujte, ukládejte a nastavujte během chvíle",
 dlpara="Stažení tapety je jednoduché: otevřete ji, klepněte na stažení, uložte do galerie a nastavte jako tapetu domovské nebo zamykací obrazovky. Oblíbené zůstávají na jednom místě v zařízení, takže tapetu můžete změnit, kdykoli chcete svěží vzhled.",
 newhead="Nové tapety s aktualizacemi",
 newpara="Postupem času se přidávají nové tapety a kategorie rostou s aktualizacemi aplikace. Vraťte se a objevte nové islámské tapety, srdce, květiny, tmavé a přírodu pro váš telefon.",
 premhead="Premium tapety",
 prempara="Tapety zdarma jsou otevřené hned, bez účtu. Měsíční nebo roční předplatné Premium odemkne všechny prémiové tapety. Předchozí nákup můžete obnovit v Nastavení.",
 simplehead="Jednoduché a krásné",
 simplepara="Velká jasná tlačítka, klidné tmavé téma a arabština a angličtina v jedné aplikaci. Luxusní Tapety 4K jsou na každý den: najděte tapetu, kterou máte rádi, stáhněte, uložte a nastavte během chvíle.",
 priv="Zásady ochrany soukromí", terms="Podmínky použití", support="Pro podporu a dotazy"),
"sk": dict(title="Luxusné Tapety 4K", short="Islamské, srdcia, kvety a tmavé tapety pre domovskú a zamykaciu obrazovku.",
 head="Luxusné Tapety 4K - Elegantné tapety pre váš telefón",
 intro="Dajte svojmu telefónu elegantný nový vzhľad s luxusnými tapetami v jednoduchej aplikácii. Prechádzajte krásne tapety podľa kategórií, pozrite si každú na celú obrazovku a potom stiahnite, uložte a nastavte tú, ktorú máte radi.",
 cats=["Islamské tapety a Ramadán","Srdcia, ruže a kvety","Tmavé a čierne tapety pre pokojnú obrazovku","Príroda, písmená a krajiny","Tapety podľa farby, rýchlo nájdite svoj štýl"],
 cathead="Kategórie tapiet pre každý vkus",
 catpara="Preskúmajte jasné kategórie s veľkými kartami: islamské, Ramadán, mešity, srdcia, kvety, farby, tmavé, písmená, príroda a krajiny. Otvorte kategóriu, prechádzajte tapety a klepnite na jednu, aby ste ju pred uložením videli na celú obrazovku alebo v rámiku telefónu.",
 feats=["Pozerajte tapety na celú obrazovku","Pozrite si trendy tapety, ktoré ľudia milujú","Označte obľúbené srdcom","Zdieľajte tapetu s priateľmi"],
 dlhead="Sťahujte, ukladajte a nastavujte počas chvíle",
 dlpara="Stiahnutie tapety je jednoduché: otvorte ju, klepnite na stiahnutie, uložte do galérie a nastavte ako tapetu domovskej alebo zamykacej obrazovky. Obľúbené zostávajú na jednom mieste v zariadení, takže tapetu môžete zmeniť, kedykoľvek chcete svieži vzhľad.",
 newhead="Nové tapety s aktualizáciami",
 newpara="Postupom času sa pridávajú nové tapety a kategórie rastú s aktualizáciami aplikácie. Vráťte sa a objavte nové islamské tapety, srdcia, kvety, tmavé a prírodu pre váš telefón.",
 premhead="Premium tapety",
 prempara="Tapety zadarmo sú otvorené hneď, bez účtu. Mesačné alebo ročné predplatné Premium odomkne všetky prémiové tapety. Predchádzajúci nákup môžete obnoviť v Nastaveniach.",
 simplehead="Jednoduché a krásne",
 simplepara="Veľké jasné tlačidlá, pokojná tmavá téma a arabčina a angličtina v jednej aplikácii. Luxusné Tapety 4K sú na každý deň: nájdite tapetu, ktorú máte radi, stiahnite, uložte a nastavte počas chvíle.",
 priv="Zásady ochrany súkromia", terms="Podmienky používania", support="Pre podporu a otázky"),
"hu-HU": dict(title="Luxus Háttérképek 4K", short="Iszlám, szívek, virágok és sötét háttérképek kezdő- és zárolási képernyőre.",
 head="Luxus Háttérképek 4K - Elegáns háttérképek a telefonodra",
 intro="Adj a telefonodnak elegáns új külsőt luxus háttérképekkel egy egyszerű alkalmazásban. Böngéssz szép háttérképeket kategóriák szerint, nézd meg mindegyiket teljes képernyőn, majd töltsd le, mentsd el és állítsd be azt, amelyiket szereted.",
 cats=["Iszlám és Ramadán háttérképek","Szívek, rózsák és virágok","Sötét és fekete háttérképek nyugodt képernyőre","Természet, betűk és országok","Háttérképek szín szerint, találd meg gyorsan a stílusod"],
 cathead="Háttérkép-kategóriák minden ízlésre",
 catpara="Fedezz fel világos kategóriákat nagy kártyákkal: iszlám, Ramadán, mecsetek, szívek, virágok, színek, sötét, betűk, természet és országok. Nyiss meg egy kategóriát, görgess a háttérképek között, és koppints egyre, hogy mentés előtt teljes képernyőn vagy telefonkeretben lásd.",
 feats=["Nézd a háttérképeket teljes képernyőn","Lásd a népszerű háttérképeket, amelyeket az emberek szeretnek","Jelöld a kedvenceket szívvel","Oszd meg a háttérképet barátokkal"],
 dlhead="Töltsd le, mentsd el és állítsd be pillanatok alatt",
 dlpara="Egy háttérkép letöltése egyszerű: nyisd meg, koppints a letöltésre, mentsd a galériába, és állítsd be kezdő- vagy zárolási háttérképnek. Kedvenceid egy helyen maradnak az eszközödön, így bármikor lecserélheted a háttérképet, ha friss külsőt szeretnél.",
 newhead="Új háttérképek frissítésekkel",
 newpara="Idővel új háttérképek érkeznek, és a kategóriák az alkalmazásfrissítésekkel nőnek. Gyere vissza, és fedezz fel új iszlám, szíves, virágos, sötét és természeti háttérképeket a telefonodra.",
 premhead="Premium háttérképek",
 prempara="Az ingyenes háttérképek azonnal nyitottak, fiók nélkül. A havi vagy éves Premium előfizetés minden prémium háttérképet felold. Korábbi vásárlást a Beállításokban állíthatsz vissza.",
 simplehead="Egyszerű és szép",
 simplepara="Nagy világos gombok, nyugodt sötét téma, arab és angol egy alkalmazásban. A Luxus Háttérképek 4K minden napra készült: találd meg a háttérképet, amelyiket szereted, töltsd le, mentsd el és állítsd be pillanatok alatt.",
 priv="Adatvédelmi irányelvek", terms="Felhasználási feltételek", support="Támogatáshoz és kérdésekhez"),
"ro": dict(title="Tapete de Lux 4K", short="Tapete islamice, inimi, flori și întunecate pentru ecranul principal și blocat.",
 head="Tapete de Lux 4K - Tapete elegante pentru telefonul tău",
 intro="Dă telefonului tău un aspect nou elegant cu tapete de lux într-o aplicație simplă și ușoară. Răsfoiește tapete frumoase pe categorii, privește fiecare pe tot ecranul, apoi descarcă, salvează și setează tapetul pe care îl iubești.",
 cats=["Tapete islamice și Ramadan","Inimi, trandafiri și flori","Tapete întunecate și negre pentru un ecran liniștit","Natură, litere și țări","Tapete după culoare, găsește-ți rapid stilul"],
 cathead="Categorii de tapete pentru fiecare gust",
 catpara="Explorează categorii clare cu carduri mari: islamic, Ramadan, moschei, inimi, flori, culori, întunecat, litere, natură și țări. Deschide o categorie, derulează tapetele și atinge unul pentru a-l vedea pe tot ecranul sau într-un cadru de telefon înainte de a-l salva.",
 feats=["Privește tapetele pe tot ecranul","Vezi tapetele populare pe care oamenii le iubesc","Marchează favoritele cu inima","Distribuie un tapet prietenilor"],
 dlhead="Descarcă, salvează și setează în câteva momente",
 dlpara="Descărcarea unui tapet este simplă: deschide-l, atinge descărcare, salvează-l în galerie și setează-l ca tapet principal sau de blocare. Favoritele rămân într-un singur loc pe dispozitiv, astfel poți schimba tapetul când vrei un aspect proaspăt.",
 newhead="Tapete noi cu actualizări",
 newpara="Tapete noi sunt adăugate în timp, iar categoriile cresc cu actualizările aplicației. Revino pentru a descoperi noi tapete islamice, inimi, flori, întunecate și natură pentru telefonul tău.",
 premhead="Tapete Premium",
 prempara="Tapetele gratuite sunt deschise imediat, fără cont. Un abonament Premium lunar sau anual deblochează toate tapetele premium. Poți restaura o achiziție anterioară din Setări.",
 simplehead="Simplu și frumos",
 simplepara="Butoane mari și clare, o temă întunecată liniștită și arabă și engleză într-o singură aplicație. Tapete de Lux 4K este făcut pentru fiecare zi: găsește un tapet pe care îl iubești, descarcă-l, salvează-l și setează-l în câteva momente.",
 priv="Politica de confidențialitate", terms="Termeni de utilizare", support="Pentru asistență și întrebări"),
"da-DK": dict(title="Luksus Tapeter 4K", short="Islamiske, hjerter, blomster og mørke tapeter til start- og låseskærm.",
 head="Luksus Tapeter 4K - Elegante tapeter til din telefon",
 intro="Giv din telefon et elegant nyt look med luksustapeter i en enkel app. Gennemse smukke tapeter efter kategori, se hvert i fuld skærm, og download, gem og indstil derefter det, du elsker.",
 cats=["Islamiske og Ramadan tapeter","Hjerter, roser og blomster","Mørke og sorte tapeter til en rolig skærm","Natur, bogstaver og lande","Tapeter efter farve, find hurtigt din stil"],
 cathead="Tapetkategorier til enhver smag",
 catpara="Udforsk klare kategorier med store kort: islamisk, Ramadan, moskeer, hjerter, blomster, farver, mørk, bogstaver, natur og lande. Åbn en kategori, rul gennem tapeterne, og tryk på et for at se det i fuld skærm eller i en telefonramme, før du gemmer det.",
 feats=["Se tapeter i fuld skærm","Se populære tapeter, som folk elsker","Marker favoritter med hjertet","Del et tapet med venner"],
 dlhead="Download, gem og indstil på få øjeblikke",
 dlpara="At downloade et tapet er enkelt: åbn det, tryk på download, gem det i dit galleri, og indstil det som start- eller låsetapet. Dine favoritter bliver ét sted på din enhed, så du kan skifte tapet, når du vil have et friskt look.",
 newhead="Nye tapeter med opdateringer",
 newpara="Nye tapeter tilføjes over tid, og kategorier vokser med appopdateringer. Kom tilbage og opdag nye islamiske, hjerte-, blomster-, mørke og naturtapeter til din telefon.",
 premhead="Premium tapeter",
 prempara="Gratis tapeter er åbne med det samme, uden konto. Et månedligt eller årligt Premium-abonnement låser alle premium tapeter op. Du kan gendanne et tidligere køb i Indstillinger.",
 simplehead="Enkel og smuk",
 simplepara="Store klare knapper, et roligt mørkt tema og arabisk og engelsk i én app. Luksus Tapeter 4K er lavet til hver dag: find et tapet, du elsker, download, gem og indstil det på få øjeblikke.",
 priv="Privatlivspolitik", terms="Brugsvilkår", support="Til support og spørgsmål"),
"fi-FI": dict(title="Ylelliset Taustakuvat 4K", short="Islamilaiset, sydämet, kukat ja tummat taustakuvat aloitus- ja lukitusnäyttöön.",
 head="Ylelliset Taustakuvat 4K - Tyylikkäät taustakuvat puhelimeesi",
 intro="Anna puhelimellesi tyylikäs uusi ilme ylellisillä taustakuvilla yksinkertaisessa sovelluksessa. Selaa kauniita taustakuvia kategorioittain, katso jokainen koko näytöllä ja lataa, tallenna ja aseta sitten se, jota rakastat.",
 cats=["Islamilaiset ja Ramadan-taustakuvat","Sydämet, ruusut ja kukat","Tummat ja mustat taustakuvat rauhalliseen näyttöön","Luonto, kirjaimet ja maat","Taustakuvat värin mukaan, löydä tyylisi nopeasti"],
 cathead="Taustakuvakategoriat jokaiseen makuun",
 catpara="Tutki selkeitä kategorioita suurilla korteilla: islamilainen, Ramadan, moskeijat, sydämet, kukat, värit, tumma, kirjaimet, luonto ja maat. Avaa kategoria, selaa taustakuvia ja napauta yhtä nähdäksesi sen koko näytöllä tai puhelinkehyksessä ennen tallennusta.",
 feats=["Katso taustakuvia koko näytöllä","Näe suositut taustakuvat, joita ihmiset rakastavat","Merkitse suosikit sydämellä","Jaa taustakuva ystävien kanssa"],
 dlhead="Lataa, tallenna ja aseta hetkessä",
 dlpara="Taustakuvan lataaminen on yksinkertaista: avaa se, napauta latausta, tallenna galleriaan ja aseta aloitus- tai lukitusnäytön taustakuvaksi. Suosikkisi pysyvät yhdessä paikassa laitteellasi, joten voit vaihtaa taustakuvaa aina, kun haluat raikkaan ilmeen.",
 newhead="Uusia taustakuvia päivityksillä",
 newpara="Uusia taustakuvia lisätään ajan myötä, ja kategoriat kasvavat sovelluspäivitysten myötä. Palaa löytämään uusia islamilaisia, sydän-, kukka-, tumma- ja luontotaustakuvia puhelimeesi.",
 premhead="Premium-taustakuvat",
 prempara="Ilmaiset taustakuvat ovat heti auki, ilman tiliä. Kuukausi- tai vuositilaus Premium avaa kaikki premium-taustakuvat. Voit palauttaa aiemman oston Asetuksista.",
 simplehead="Yksinkertainen ja kaunis",
 simplepara="Suuret selkeät painikkeet, rauhallinen tumma teema sekä arabia ja englanti yhdessä sovelluksessa. Ylelliset Taustakuvat 4K on tehty joka päivälle: löydä taustakuva, jota rakastat, lataa, tallenna ja aseta se hetkessä.",
 priv="Tietosuojakäytäntö", terms="Käyttöehdot", support="Tukeen ja kysymyksiin"),
"sv-SE": dict(title="Lyxiga Bakgrundsbilder 4K", short="Islamiska, hjärtan, blommor och mörka bakgrunder för start- och låsskärm.",
 head="Lyxiga Bakgrundsbilder 4K - Eleganta bakgrunder för din telefon",
 intro="Ge din telefon ett elegant nytt utseende med lyxiga bakgrundsbilder i en enkel app. Bläddra bland vackra bakgrunder efter kategori, se varje i helskärm och ladda sedan ner, spara och ställ in den du älskar.",
 cats=["Islamiska och Ramadan-bakgrunder","Hjärtan, rosor och blommor","Mörka och svarta bakgrunder för en lugn skärm","Natur, bokstäver och länder","Bakgrunder efter färg, hitta din stil snabbt"],
 cathead="Bakgrundskategorier för varje smak",
 catpara="Utforska tydliga kategorier med stora kort: islamisk, Ramadan, moskéer, hjärtan, blommor, färger, mörk, bokstäver, natur och länder. Öppna en kategori, bläddra bland bakgrunderna och tryck på en för att se den i helskärm eller i en telefonram innan du sparar den.",
 feats=["Se bakgrunder i helskärm","Se populära bakgrunder som folk älskar","Markera favoriter med hjärtat","Dela en bakgrund med vänner"],
 dlhead="Ladda ner, spara och ställ in på några ögonblick",
 dlpara="Att ladda ner en bakgrund är enkelt: öppna den, tryck på ladda ner, spara den i ditt galleri och ställ in den som start- eller låsbakgrund. Dina favoriter stannar på en plats på din enhet, så du kan byta bakgrund när du vill ha ett fräscht utseende.",
 newhead="Nya bakgrunder med uppdateringar",
 newpara="Nya bakgrunder läggs till över tid och kategorier växer med appuppdateringar. Kom tillbaka och upptäck nya islamiska, hjärt-, blom-, mörka och naturbakgrunder för din telefon.",
 premhead="Premium-bakgrunder",
 prempara="Gratis bakgrunder är öppna direkt, utan konto. En månads- eller årsprenumeration Premium låser upp alla premiumbakgrunder. Du kan återställa ett tidigare köp i Inställningar.",
 simplehead="Enkel och vacker",
 simplepara="Stora tydliga knappar, ett lugnt mörkt tema och arabiska och engelska i en app. Lyxiga Bakgrundsbilder 4K är gjord för varje dag: hitta en bakgrund du älskar, ladda ner, spara och ställ in den på några ögonblick.",
 priv="Integritetspolicy", terms="Användarvillkor", support="För support och frågor"),
"no-NO": dict(title="Luksus Bakgrunner 4K", short="Islamske, hjerter, blomster og mørke bakgrunner til start- og låseskjerm.",
 head="Luksus Bakgrunner 4K - Elegante bakgrunner til telefonen din",
 intro="Gi telefonen din et elegant nytt utseende med luksusbakgrunner i en enkel app. Bla gjennom vakre bakgrunner etter kategori, se hver i fullskjerm, og last deretter ned, lagre og still inn den du elsker.",
 cats=["Islamske og Ramadan-bakgrunner","Hjerter, roser og blomster","Mørke og svarte bakgrunner til en rolig skjerm","Natur, bokstaver og land","Bakgrunner etter farge, finn stilen din raskt"],
 cathead="Bakgrunnskategorier for enhver smak",
 catpara="Utforsk klare kategorier med store kort: islamsk, Ramadan, moskeer, hjerter, blomster, farger, mørk, bokstaver, natur og land. Åpne en kategori, bla gjennom bakgrunnene og trykk på en for å se den i fullskjerm eller i en telefonramme før du lagrer den.",
 feats=["Se bakgrunner i fullskjerm","Se populære bakgrunner som folk elsker","Merk favoritter med hjertet","Del en bakgrunn med venner"],
 dlhead="Last ned, lagre og still inn på få øyeblikk",
 dlpara="Å laste ned en bakgrunn er enkelt: åpne den, trykk på last ned, lagre den i galleriet ditt og still den inn som start- eller låsebakgrunn. Favorittene dine blir på ett sted på enheten din, så du kan bytte bakgrunn når du vil ha et friskt utseende.",
 newhead="Nye bakgrunner med oppdateringer",
 newpara="Nye bakgrunner legges til over tid, og kategorier vokser med appoppdateringer. Kom tilbake og oppdag nye islamske, hjerte-, blomster-, mørke og naturbakgrunner til telefonen din.",
 premhead="Premium-bakgrunner",
 prempara="Gratis bakgrunner er åpne med en gang, uten konto. Et måneds- eller årsabonnement Premium låser opp alle premiumbakgrunner. Du kan gjenopprette et tidligere kjøp i Innstillinger.",
 simplehead="Enkel og vakker",
 simplepara="Store klare knapper, et rolig mørkt tema og arabisk og engelsk i én app. Luksus Bakgrunner 4K er laget for hver dag: finn en bakgrunn du elsker, last ned, lagre og still den inn på få øyeblikk.",
 priv="Personvernerklæring", terms="Bruksvilkår", support="For støtte og spørsmål"),
"id": dict(title="Wallpaper Mewah 4K", short="Wallpaper Islami, hati, bunga, dan gelap untuk layar utama dan kunci.",
 head="Wallpaper Mewah 4K - Wallpaper elegan untuk ponsel Anda",
 intro="Beri ponsel Anda tampilan baru yang elegan dengan wallpaper mewah dalam aplikasi yang sederhana dan mudah. Jelajahi wallpaper indah berdasarkan kategori, lihat setiap wallpaper layar penuh, lalu unduh, simpan, dan atur yang Anda sukai.",
 cats=["Wallpaper Islami dan Ramadan","Hati, mawar, dan bunga","Wallpaper gelap dan hitam untuk layar yang tenang","Alam, huruf, dan negara","Wallpaper berdasarkan warna, temukan gaya Anda dengan cepat"],
 cathead="Kategori wallpaper untuk setiap selera",
 catpara="Jelajahi kategori yang jelas dengan kartu besar: Islami, Ramadan, masjid, hati, bunga, warna, gelap, huruf, alam, dan negara. Buka kategori, gulir wallpaper, dan ketuk satu untuk melihatnya layar penuh atau dalam bingkai ponsel sebelum menyimpannya.",
 feats=["Lihat wallpaper layar penuh","Lihat wallpaper tren yang disukai orang","Tandai favorit dengan hati","Bagikan wallpaper dengan teman"],
 dlhead="Unduh, simpan, dan atur dalam sekejap",
 dlpara="Mengunduh wallpaper itu sederhana: buka, ketuk unduh, simpan ke galeri Anda, dan atur sebagai wallpaper layar utama atau kunci. Favorit Anda tetap di satu tempat di perangkat Anda, jadi Anda dapat mengganti wallpaper kapan pun Anda ingin tampilan segar.",
 newhead="Wallpaper baru dengan pembaruan",
 newpara="Wallpaper baru ditambahkan dari waktu ke waktu, dan kategori bertambah dengan pembaruan aplikasi. Kembali untuk menemukan wallpaper Islami, hati, bunga, gelap, dan alam baru untuk ponsel Anda.",
 premhead="Wallpaper Premium",
 prempara="Wallpaper gratis terbuka langsung, tanpa akun. Langganan Premium bulanan atau tahunan membuka semua wallpaper premium. Anda dapat memulihkan pembelian sebelumnya dari Pengaturan.",
 simplehead="Sederhana dan indah",
 simplepara="Tombol besar yang jelas, tema gelap yang tenang, serta Arab dan Inggris dalam satu aplikasi. Wallpaper Mewah 4K dibuat untuk setiap hari: temukan wallpaper yang Anda sukai, unduh, simpan, dan atur dalam sekejap.",
 priv="Kebijakan Privasi", terms="Syarat Penggunaan", support="Untuk dukungan dan pertanyaan"),
"vi": dict(title="Hình Nền Sang Trọng 4K", short="Hình nền Hồi giáo, trái tim, hoa và tối cho màn hình chính và khóa.",
 head="Hình Nền Sang Trọng 4K - Hình nền thanh lịch cho điện thoại của bạn",
 intro="Mang đến cho điện thoại của bạn vẻ ngoài mới thanh lịch với hình nền sang trọng trong một ứng dụng đơn giản và dễ dùng. Duyệt hình nền đẹp theo danh mục, xem từng hình toàn màn hình, rồi tải xuống, lưu và đặt hình bạn yêu thích.",
 cats=["Hình nền Hồi giáo và Ramadan","Trái tim, hoa hồng và hoa","Hình nền tối và đen cho màn hình yên tĩnh","Thiên nhiên, chữ cái và quốc gia","Hình nền theo màu, tìm phong cách của bạn nhanh chóng"],
 cathead="Danh mục hình nền cho mọi sở thích",
 catpara="Khám phá các danh mục rõ ràng với thẻ lớn: Hồi giáo, Ramadan, nhà thờ Hồi giáo, trái tim, hoa, màu sắc, tối, chữ cái, thiên nhiên và quốc gia. Mở một danh mục, cuộn qua hình nền và chạm vào một hình để xem toàn màn hình hoặc trong khung điện thoại trước khi lưu.",
 feats=["Xem hình nền toàn màn hình","Xem hình nền thịnh hành mà mọi người yêu thích","Đánh dấu yêu thích bằng trái tim","Chia sẻ hình nền với bạn bè"],
 dlhead="Tải xuống, lưu và đặt trong chốc lát",
 dlpara="Tải xuống hình nền thật đơn giản: mở hình, chạm tải xuống, lưu vào thư viện của bạn và đặt làm hình nền màn hình chính hoặc khóa. Mục yêu thích của bạn ở một nơi trên thiết bị, để bạn có thể đổi hình nền bất cứ khi nào muốn vẻ ngoài mới.",
 newhead="Hình nền mới với các bản cập nhật",
 newpara="Hình nền mới được thêm theo thời gian và các danh mục phát triển với các bản cập nhật ứng dụng. Quay lại để khám phá hình nền Hồi giáo, trái tim, hoa, tối và thiên nhiên mới cho điện thoại của bạn.",
 premhead="Hình nền Premium",
 prempara="Hình nền miễn phí mở ngay, không cần tài khoản. Gói Premium hàng tháng hoặc hàng năm mở khóa tất cả hình nền premium. Bạn có thể khôi phục giao dịch mua trước từ Cài đặt.",
 simplehead="Đơn giản và đẹp",
 simplepara="Nút lớn rõ ràng, chủ đề tối yên tĩnh, và tiếng Ả Rập và tiếng Anh trong một ứng dụng. Hình Nền Sang Trọng 4K được làm cho mỗi ngày: tìm hình nền bạn yêu thích, tải xuống, lưu và đặt trong chốc lát.",
 priv="Chính sách bảo mật", terms="Điều khoản sử dụng", support="Để hỗ trợ và thắc mắc"),
"th": dict(title="วอลเปเปอร์หรู 4K", short="วอลเปเปอร์อิสลาม หัวใจ ดอกไม้ และมืด สำหรับหน้าจอหลักและล็อก",
 head="วอลเปเปอร์หรู 4K - วอลเปเปอร์สวยงามสำหรับโทรศัพท์ของคุณ",
 intro="มอบรูปลักษณ์ใหม่ที่สวยงามให้โทรศัพท์ของคุณด้วยวอลเปเปอร์หรูในแอปที่เรียบง่ายและใช้งานง่าย เรียกดูวอลเปเปอร์สวยงามตามหมวดหมู่ ดูแต่ละภาพเต็มหน้าจอ แล้วดาวน์โหลด บันทึก และตั้งภาพที่คุณรัก",
 cats=["วอลเปเปอร์อิสลามและรอมฎอน","หัวใจ กุหลาบ และดอกไม้","วอลเปเปอร์มืดและดำสำหรับหน้าจอที่สงบ","ธรรมชาติ ตัวอักษร และประเทศ","วอลเปเปอร์ตามสี ค้นหาสไตล์ของคุณอย่างรวดเร็ว"],
 cathead="หมวดหมู่วอลเปเปอร์สำหรับทุกรสนิยม",
 catpara="สำรวจหมวดหมู่ที่ชัดเจนด้วยการ์ดขนาดใหญ่: อิสลาม รอมฎอน มัสยิด หัวใจ ดอกไม้ สี มืด ตัวอักษร ธรรมชาติ และประเทศ เปิดหมวดหมู่ เลื่อนดูวอลเปเปอร์ และแตะภาพหนึ่งเพื่อดูเต็มหน้าจอหรือในกรอบโทรศัพท์ก่อนบันทึก",
 feats=["ดูวอลเปเปอร์เต็มหน้าจอ","ดูวอลเปเปอร์ยอดนิยมที่ผู้คนรัก","ทำเครื่องหมายรายการโปรดด้วยหัวใจ","แชร์วอลเปเปอร์กับเพื่อน"],
 dlhead="ดาวน์โหลด บันทึก และตั้งค่าในพริบตา",
 dlpara="การดาวน์โหลดวอลเปเปอร์นั้นง่าย: เปิดภาพ แตะดาวน์โหลด บันทึกลงแกลเลอรีของคุณ และตั้งเป็นวอลเปเปอร์หน้าจอหลักหรือล็อก รายการโปรดของคุณอยู่ในที่เดียวบนอุปกรณ์ คุณจึงเปลี่ยนวอลเปเปอร์ได้ทุกเมื่อที่ต้องการรูปลักษณ์ใหม่",
 newhead="วอลเปเปอร์ใหม่พร้อมการอัปเดต",
 newpara="วอลเปเปอร์ใหม่จะถูกเพิ่มเมื่อเวลาผ่านไป และหมวดหมู่เติบโตไปพร้อมกับการอัปเดตแอป กลับมาค้นพบวอลเปเปอร์อิสลาม หัวใจ ดอกไม้ มืด และธรรมชาติใหม่สำหรับโทรศัพท์ของคุณ",
 premhead="วอลเปเปอร์ Premium",
 prempara="วอลเปเปอร์ฟรีเปิดทันทีโดยไม่ต้องมีบัญชี การสมัคร Premium รายเดือนหรือรายปีปลดล็อกวอลเปเปอร์พรีเมียมทั้งหมด คุณสามารถกู้คืนการซื้อก่อนหน้าจากการตั้งค่า",
 simplehead="เรียบง่ายและสวยงาม",
 simplepara="ปุ่มขนาดใหญ่ชัดเจน ธีมมืดที่สงบ และภาษาอาหรับและอังกฤษในแอปเดียว วอลเปเปอร์หรู 4K สร้างมาเพื่อทุกวัน: ค้นหาวอลเปเปอร์ที่คุณรัก ดาวน์โหลด บันทึก และตั้งค่าในพริบตา",
 priv="นโยบายความเป็นส่วนตัว", terms="ข้อกำหนดการใช้งาน", support="สำหรับการสนับสนุนและคำถาม"),
"hi-IN": dict(title="लक्ज़री वॉलपेपर 4K", short="इस्लामी, दिल, फूल और डार्क वॉलपेपर होम और लॉक स्क्रीन के लिए।",
 head="लक्ज़री वॉलपेपर 4K - आपके फोन के लिए सुंदर वॉलपेपर",
 intro="एक सरल और आसान ऐप में लक्ज़री वॉलपेपर के साथ अपने फोन को सुंदर नया रूप दें। श्रेणी के अनुसार सुंदर वॉलपेपर देखें, हर एक को पूरी स्क्रीन पर देखें, फिर जो पसंद हो उसे डाउनलोड करें, सहेजें और सेट करें।",
 cats=["इस्लामी और रमज़ान वॉलपेपर","दिल, गुलाब और फूल","शांत स्क्रीन के लिए डार्क और काले वॉलपेपर","प्रकृति, अक्षर और देश","रंग के अनुसार वॉलपेपर, अपनी शैली जल्दी खोजें"],
 cathead="हर पसंद के लिए वॉलपेपर श्रेणियाँ",
 catpara="बड़े कार्ड के साथ स्पष्ट श्रेणियाँ देखें: इस्लामी, रमज़ान, मस्जिद, दिल, फूल, रंग, डार्क, अक्षर, प्रकृति और देश। एक श्रेणी खोलें, वॉलपेपर स्क्रॉल करें और सहेजने से पहले पूरी स्क्रीन या फोन फ्रेम में देखने के लिए एक पर टैप करें।",
 feats=["वॉलपेपर पूरी स्क्रीन पर देखें","लोगों को पसंद आने वाले ट्रेंडिंग वॉलपेपर देखें","दिल से पसंदीदा चिह्नित करें","दोस्तों के साथ वॉलपेपर साझा करें"],
 dlhead="क्षणों में डाउनलोड करें, सहेजें और सेट करें",
 dlpara="वॉलपेपर डाउनलोड करना सरल है: इसे खोलें, डाउनलोड पर टैप करें, अपनी गैलरी में सहेजें और होम या लॉक स्क्रीन वॉलपेपर के रूप में सेट करें। आपके पसंदीदा आपके डिवाइस पर एक ही जगह रहते हैं, इसलिए जब चाहें नया रूप पाने के लिए वॉलपेपर बदल सकते हैं।",
 newhead="अपडेट के साथ नए वॉलपेपर",
 newpara="समय के साथ नए वॉलपेपर जोड़े जाते हैं और ऐप अपडेट के साथ श्रेणियाँ बढ़ती हैं। अपने फोन के लिए नए इस्लामी, दिल, फूल, डार्क और प्रकृति वॉलपेपर खोजने के लिए वापस आएं।",
 premhead="Premium वॉलपेपर",
 prempara="मुफ़्त वॉलपेपर बिना खाते के तुरंत खुले हैं। मासिक या वार्षिक Premium सदस्यता सभी प्रीमियम वॉलपेपर खोलती है। आप सेटिंग्स से पिछली खरीद बहाल कर सकते हैं।",
 simplehead="सरल और सुंदर",
 simplepara="बड़े स्पष्ट बटन, शांत डार्क थीम, और एक ऐप में अरबी और अंग्रेज़ी। लक्ज़री वॉलपेपर 4K हर दिन के लिए बना है: जो वॉलपेपर पसंद हो उसे खोजें, डाउनलोड करें, सहेजें और क्षणों में सेट करें।",
 priv="गोपनीयता नीति", terms="उपयोग की शर्तें", support="सहायता और प्रश्नों के लिए"),
"ja-JP": dict(title="豪華な壁紙 4K", short="イスラム、ハート、花、ダークな壁紙をホームとロック画面に。",
 head="豪華な壁紙 4K - あなたの電話のためのエレガントな壁紙",
 intro="シンプルで簡単なアプリの豪華な壁紙で、電話にエレガントな新しい見た目を与えましょう。カテゴリごとに美しい壁紙を閲覧し、それぞれを全画面で見て、気に入ったものをダウンロード、保存、設定しましょう。",
 cats=["イスラムとラマダンの壁紙","ハート、バラ、花","落ち着いた画面のためのダークで黒い壁紙","自然、文字、国","色別の壁紙、あなたのスタイルをすぐに見つけましょう"],
 cathead="あらゆる好みのための壁紙カテゴリ",
 catpara="大きなカードで明確なカテゴリを探索しましょう：イスラム、ラマダン、モスク、ハート、花、色、ダーク、文字、自然、国。カテゴリを開き、壁紙をスクロールし、保存する前に全画面または電話フレームで見るために1つをタップしましょう。",
 feats=["壁紙を全画面で見る","人々が愛する人気の壁紙を見る","ハートでお気に入りをマーク","友達と壁紙を共有"],
 dlhead="すぐにダウンロード、保存、設定",
 dlpara="壁紙のダウンロードは簡単です：開いて、ダウンロードをタップし、ギャラリーに保存して、ホームまたはロック画面の壁紙として設定しましょう。お気に入りはデバイスの一か所に残るので、新しい見た目が欲しいときにいつでも壁紙を変えられます。",
 newhead="アップデートで新しい壁紙",
 newpara="時間とともに新しい壁紙が追加され、カテゴリはアプリのアップデートで成長します。あなたの電話のための新しいイスラム、ハート、花、ダーク、自然の壁紙を見つけに戻ってきましょう。",
 premhead="Premium 壁紙",
 prempara="無料の壁紙はアカウントなしですぐに開いています。月額または年額の Premium サブスクリプションですべてのプレミアム壁紙が開きます。設定から以前の購入を復元できます。",
 simplehead="シンプルで美しい",
 simplepara="大きく明確なボタン、落ち着いたダークテーマ、そして1つのアプリにアラビア語と英語。豪華な壁紙 4K は毎日のために作られました：気に入った壁紙を見つけて、ダウンロード、保存、すぐに設定しましょう。",
 priv="プライバシーポリシー", terms="利用規約", support="サポートと質問"),
"ko-KR": dict(title="럭셔리 배경화면 4K", short="이슬람, 하트, 꽃, 다크 배경화면을 홈과 잠금 화면에.",
 head="럭셔리 배경화면 4K - 당신의 휴대폰을 위한 우아한 배경화면",
 intro="간단하고 쉬운 앱의 럭셔리 배경화면으로 휴대폰에 우아한 새 모습을 주세요. 카테고리별로 아름다운 배경화면을 둘러보고, 각각을 전체 화면으로 본 뒤, 마음에 드는 것을 다운로드하고 저장하고 설정하세요.",
 cats=["이슬람과 라마단 배경화면","하트, 장미, 꽃","차분한 화면을 위한 다크하고 검은 배경화면","자연, 글자, 나라","색상별 배경화면, 당신의 스타일을 빨리 찾으세요"],
 cathead="모든 취향을 위한 배경화면 카테고리",
 catpara="큰 카드로 명확한 카테고리를 탐색하세요: 이슬람, 라마단, 모스크, 하트, 꽃, 색상, 다크, 글자, 자연, 나라. 카테고리를 열고 배경화면을 스크롤한 뒤, 저장하기 전에 전체 화면이나 휴대폰 프레임으로 보려면 하나를 탭하세요.",
 feats=["배경화면을 전체 화면으로 보기","사람들이 사랑하는 인기 배경화면 보기","하트로 즐겨찾기 표시","친구와 배경화면 공유"],
 dlhead="순식간에 다운로드, 저장, 설정",
 dlpara="배경화면 다운로드는 간단합니다: 열고, 다운로드를 탭하고, 갤러리에 저장한 뒤 홈 또는 잠금 화면 배경화면으로 설정하세요. 즐겨찾기는 기기의 한곳에 남아 있어, 새로운 모습을 원할 때 언제든 배경화면을 바꿀 수 있습니다.",
 newhead="업데이트와 함께 새 배경화면",
 newpara="시간이 지나며 새 배경화면이 추가되고 카테고리는 앱 업데이트와 함께 성장합니다. 당신의 휴대폰을 위한 새 이슬람, 하트, 꽃, 다크, 자연 배경화면을 찾으러 돌아오세요.",
 premhead="Premium 배경화면",
 prempara="무료 배경화면은 계정 없이 바로 열려 있습니다. 월간 또는 연간 Premium 구독으로 모든 프리미엄 배경화면이 열립니다. 설정에서 이전 구매를 복원할 수 있습니다.",
 simplehead="간단하고 아름답게",
 simplepara="크고 명확한 버튼, 차분한 다크 테마, 그리고 하나의 앱에 아랍어와 영어. 럭셔리 배경화면 4K는 매일 쓰도록 만들어졌습니다: 마음에 드는 배경화면을 찾고, 다운로드하고, 저장하고, 순식간에 설정하세요.",
 priv="개인정보 처리방침", terms="이용 약관", support="지원 및 문의"),
"zh-CN": dict(title="豪华手机壁纸 4K", short="伊斯兰、爱心、花朵和深色壁纸，适用于主屏幕和锁屏。",
 head="豪华手机壁纸 4K - 为您的手机打造优雅壁纸",
 intro="用简单易用的应用中的豪华壁纸，为您的手机带来优雅的新外观。按类别浏览美丽的壁纸，全屏查看每一张，然后下载、保存并设置您喜欢的那张。",
 cats=["伊斯兰和斋月壁纸","爱心、玫瑰和花朵","深色和黑色壁纸，带来安静的屏幕","自然、字母和国家","按颜色浏览壁纸，快速找到您的风格"],
 cathead="适合各种品味的壁纸类别",
 catpara="探索带有大卡片的清晰类别：伊斯兰、斋月、清真寺、爱心、花朵、颜色、深色、字母、自然和国家。打开一个类别，滚动壁纸，点按一张即可在保存前全屏或在手机框中查看。",
 feats=["全屏查看壁纸","查看人们喜爱的热门壁纸","用爱心标记收藏","与朋友分享壁纸"],
 dlhead="瞬间下载、保存和设置",
 dlpara="下载壁纸很简单：打开它，点按下载，保存到您的图库，并设置为主屏幕或锁屏壁纸。您的收藏留在设备的一个地方，因此您可以随时更换壁纸，获得新鲜外观。",
 newhead="更新带来新壁纸",
 newpara="随着时间推移会添加新壁纸，类别也会随应用更新而增长。回来为您的手机发现新的伊斯兰、爱心、花朵、深色和自然壁纸。",
 premhead="Premium 壁纸",
 prempara="免费壁纸立即开放，无需账户。按月或按年的 Premium 订阅可解锁所有高级壁纸。您可以从设置中恢复之前的购买。",
 simplehead="简单而美丽",
 simplepara="大而清晰的按钮、安静的深色主题，以及一个应用中的阿拉伯语和英语。豪华手机壁纸 4K 为每一天而打造：找到您喜欢的壁纸，下载、保存并瞬间设置。",
 priv="隐私政策", terms="使用条款", support="支持与咨询"),
"iw-IL": dict(title="רקעים יוקרתיים 4K", short="רקעים אסלאמיים, לבבות, פרחים וכהים למסך הבית והנעילה.",
 head="רקעים יוקרתיים 4K - רקעים אלגנטיים לטלפון שלך",
 intro="תן לטלפון שלך מראה חדש ואלגנטי עם רקעים יוקרתיים באפליקציה פשוטה וקלה. עיין ברקעים יפים לפי קטגוריה, צפה בכל אחד במסך מלא, ואז הורד, שמור והגדר את זה שאתה אוהב.",
 cats=["רקעים אסלאמיים ורמדאן","לבבות, ורדים ופרחים","רקעים כהים ושחורים למסך רגוע","טבע, אותיות ומדינות","רקעים לפי צבע, מצא את הסגנון שלך מהר"],
 cathead="קטגוריות רקעים לכל טעם",
 catpara="חקור קטגוריות ברורות עם כרטיסים גדולים: אסלאמי, רמדאן, מסגדים, לבבות, פרחים, צבעים, כהה, אותיות, טבע ומדינות. פתח קטגוריה, גלול בין הרקעים והקש על אחד כדי לראות אותו במסך מלא או בתוך מסגרת טלפון לפני השמירה.",
 feats=["צפה ברקעים במסך מלא","ראה רקעים פופולריים שאנשים אוהבים","סמן מועדפים בלב","שתף רקע עם חברים"],
 dlhead="הורד, שמור והגדר ברגעים",
 dlpara="הורדת רקע היא פשוטה: פתח אותו, הקש על הורדה, שמור אותו בגלריה שלך והגדר אותו כרקע מסך הבית או הנעילה. המועדפים שלך נשארים במקום אחד במכשיר שלך, כך שתוכל להחליף רקע בכל פעם שתרצה מראה חדש.",
 newhead="רקעים חדשים עם עדכונים",
 newpara="רקעים חדשים מתווספים עם הזמן והקטגוריות גדלות עם עדכוני האפליקציה. חזור כדי לגלות רקעים אסלאמיים, לבבות, פרחים, כהים וטבע חדשים לטלפון שלך.",
 premhead="רקעי Premium",
 prempara="רקעים חינמיים פתוחים מיד, בלי חשבון. מנוי Premium חודשי או שנתי פותח את כל רקעי הפרימיום. אתה יכול לשחזר רכישה קודמת מההגדרות.",
 simplehead="פשוט ויפה",
 simplepara="כפתורים גדולים וברורים, ערכת נושא כהה ורגועה, וערבית ואנגלית באפליקציה אחת. רקעים יוקרתיים 4K נוצרו לכל יום: מצא רקע שאתה אוהב, הורד, שמור והגדר ברגעים.",
 priv="מדיניות פרטיות", terms="תנאי שימוש", support="לתמיכה ושאלות"),
}
def full(d):
    cats="\n".join("✅ "+c for c in d["cats"])
    feats="\n".join("✅ "+c for c in d["feats"])
    return (f"🌟 {d['head']}\n\n{d['intro']}\n\n{cats}\n\n🖼️ {d['cathead']}\n\n{d['catpara']}\n\n{feats}\n\n"
            f"⬇️ {d['dlhead']}\n\n{d['dlpara']}\n\n✨ {d['newhead']}\n\n{d['newpara']}\n\n👑 {d['premhead']}\n\n{d['prempara']}\n\n"
            f"🎀 {d['simplehead']}\n\n{d['simplepara']}\n\n{d['priv']}: https://roidnet.com/links/app-privacy.html\n"
            f"{d['terms']}: https://roidnet.com/links/app-terms.html\n{d['support']}: info@roidnet.com")
if __name__=="__main__":
    for k,d in L.items():
        print(k,len(d["title"]),len(d["short"]),len(full(d)))
        assert len(d["title"])<=30 and len(d["short"])<=80 and len(full(d))<=4000,(k,len(d["title"]),len(d["short"]))
    print("count",len(L),"OK")

USD={"phonewallpaper.mo":1.99,"phonewallpaper.mo.discount":0.99,"phonewallpaper.yr":14.99,"phonewallpaper.yr.discount":9.99,"disable_ads":0.49}
# TRY at fleet rate ~30.5 TRY/USD (quitvaping/citizenshiptest yearly 19.99 = ~607-610 TRY),
# rounded to .99 price points. Turkish users rated 4.14 vs US 4.86; old TRY implied 54-62/USD.
TRY={"phonewallpaper.mo":59.99,"phonewallpaper.mo.discount":29.99,"phonewallpaper.yr":449.99,"phonewallpaper.yr.discount":299.99,"disable_ads":14.99}
def convert(usd):
    st,conv=http("POST",f"{B}/pricing:convertRegionPrices",{"price":money(usd)})
    assert st==200,conv
    print("CONVERT_KEYS",sorted(conv.keys()),"regionsVersion",conv.get("regionsVersion"))
    return conv
def reprice():
    prods=read_products("BEFORE")
    # subscriptions
    reqs=[]
    for pid,usd in USD.items():
        if pid=="disable_ads": continue
        s=copy.deepcopy(prods[pid]); conv=convert(usd); converted=conv.get("convertedRegionPrices",{})
        for bp in s.get("basePlans",[]):
            bp.pop("state",None)
            for cfg in bp.get("regionalConfigs",[]):
                rc=cfg["regionCode"]
                if rc=="US": cfg["price"]=money(usd)
                elif rc=="TR": cfg["price"]=money(TRY[pid],"TRY")
                elif converted.get(rc,{}).get("price"): cfg["price"]=converted[rc]["price"]
            other=conv.get("convertedOtherRegionsPrice") or {}
            if bp.get("otherRegionsConfig") is not None:
                if other.get("usdPrice"): bp["otherRegionsConfig"]["usdPrice"]=other["usdPrice"]
                if other.get("eurPrice"): bp["otherRegionsConfig"]["eurPrice"]=other["eurPrice"]
        s["regionsVersion"]=conv.get("regionsVersion") or s.get("regionsVersion")
        reqs.append({"subscription":s,"updateMask":"basePlans","regionsVersion":conv.get("regionsVersion") or s.get("regionsVersion"),"latencyTolerance":"PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
        print("REPRICE_SUB",pid,usd,"TRY",TRY[pid])
    st,d=http("POST",f"{B}/subscriptions:batchUpdate",{"requests":reqs})
    print("SUBS_BATCH",st,json.dumps(d)[:800]); assert st==200,d
    # one-time disable_ads
    pid="disable_ads"; usd=USD[pid]; s=copy.deepcopy(prods[pid]); conv=convert(usd); converted=conv.get("convertedRegionPrices",{})
    po=s["purchaseOptions"][0]; po.pop("state",None)
    for cfg in po["regionalPricingAndAvailabilityConfigs"]:
        rc=cfg["regionCode"]
        if rc=="US": cfg["price"]=money(usd)
        elif rc=="TR": cfg["price"]=money(TRY[pid],"TRY")
        elif converted.get(rc,{}).get("price"): cfg["price"]=converted[rc]["price"]
    other=conv.get("convertedOtherRegionsPrice") or {}
    if po.get("newRegionsConfig") is not None:
        if other.get("usdPrice"): po["newRegionsConfig"]["usdPrice"]=other["usdPrice"]
        if other.get("eurPrice"): po["newRegionsConfig"]["eurPrice"]=other["eurPrice"]
    st,d=http("POST",f"{B}/oneTimeProducts:batchUpdate",{"requests":[{"oneTimeProduct":s,"updateMask":"purchaseOptions","regionsVersion":conv.get("regionsVersion") or s.get("regionsVersion"),"allowMissing":False,"latencyTolerance":"PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"}]})
    print("OTP_BATCH",st,json.dumps(d)[:800]); assert st==200,d
def apply_listings():
    st,ed=http("POST",f"{B}/edits",{}); assert st==200,ed; eid=ed["id"]
    print("EDIT",eid)
    for lang,d in L.items():
        body={"language":lang,"title":d["title"],"shortDescription":d["short"],"fullDescription":full(d)}
        st,r=http("PUT",f"{B}/edits/{eid}/listings/{lang}",body)
        print("PUT_LISTING",lang,st)
        assert st==200,(lang,r)
    st,r=http("POST",f"{B}/edits/{eid}:validate",{}); print("VALIDATE",st,json.dumps(r)[:500]); assert st==200,r
    st,r=http("POST",f"{B}/edits/{eid}:commit?changesNotSentForReview=false",{})
    print("COMMIT_SEND",st,json.dumps(r)[:500])
    if st!=200:
        st2,r2=http("POST",f"{B}/edits/{eid}:commit",{})
        print("COMMIT_OMIT",st2,json.dumps(r2)[:500]); assert st2==200,r2
def verify():
    listings,det=read_state("VERIFY")
    titles={l["language"]:l.get("title") for l in listings}
    shorts={l["language"]:l.get("shortDescription") for l in listings}
    assert len(listings)==29,len(listings)
    for lang,d in L.items():
        assert titles.get(lang)==d["title"],(lang,titles.get(lang))
        assert shorts.get(lang)==d["short"],lang
    assert titles.get("en-US")=="Luxury Phone Wallpapers 4K"
    print("VERIFY_LISTINGS_OK distinct_titles",len(set(titles.values())),"distinct_shorts",len(set(shorts.values())))
    prods=read_products("VERIFY")
    for pid,usd in USD.items():
        s=prods[pid]
        if pid=="disable_ads": cfgs=s["purchaseOptions"][0]["regionalPricingAndAvailabilityConfigs"]
        else: cfgs=s["basePlans"][0]["regionalConfigs"]
        pick={c["regionCode"]:c["price"] for c in cfgs}
        assert abs(val(pick["US"])-usd)<0.001,(pid,pick["US"])
        assert abs(val(pick["TR"])-TRY[pid])<0.001,(pid,pick["TR"])
        print("VERIFY_PRICE",pid,"US",fmt(pick["US"]),"TR",fmt(pick["TR"]),"SA",fmt(pick["SA"]),"regions",len(cfgs))
    print("RESULT VERIFY OK")
if MODE=="inspect":
    read_state("INSPECT"); read_products("INSPECT"); print("RESULT INSPECT OK")
elif MODE=="apply":
    reprice(); apply_listings(); verify(); print("RESULT APPLY OK")
elif MODE=="verify":
    verify()
else:
    raise SystemExit("bad MODE "+MODE)
