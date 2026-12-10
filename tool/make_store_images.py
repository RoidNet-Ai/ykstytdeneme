import sys,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=str(HERE.parent)
sys.path.insert(0,str(HERE/'store'))
from frame_lib import frame, feature
pal=dict(bg1=(14,24,92),bg2=(52,92,232),accent=(255,214,64),fg=(255,255,255),fg2=(222,230,255))
LAT=f'{R}/assets/fonts/ptsans/PTSans-Bold.ttf'; LATR=f'{R}/assets/fonts/ptsans/PTSans-Regular.ttf'
ARB=f'{R}/assets/fonts/almarai/Almarai-ExtraBold.ttf'; ARR=f'{R}/assets/fonts/almarai/Almarai-Regular.ttf'
# Each locale reads its own render, so an Arabic listing gets Arabic screens.
files=['05_quiz_question','06_quiz_wrong_explained','07_quiz_math_correct','08_results','03_deneme','02_topics','04_stats','01_home']
caps={
'tr-TR':[('Paragraf sorularını çöz','Oku, düşün, doğru seçeneği bul'),('Yanlışını açıklamayla gör','Neden yanlış olduğunu öğren'),('Matematikte çözümlü sonuç','Kısa açıklamayla doğru cevap'),('Deneme sonunda netini gör','Doğru, yanlış ve boş tek ekranda'),('Süreli TYT denemesi','35 dakikalık mini deneme'),('Derse ve konuya göre çalış','Türkçe, sosyal, matematik, fen'),('Neti ve ilerlemeni takip et','Son denemelerin ders ders'),('Sınav tarihine geri sayım','Günlük hedef ve seri')],
'en-US':[('Solve paragraph questions','Read, think, find the right option'),('See why you were wrong','A short explanation after each answer'),('Worked math answers','The right answer with a short solution'),('See your net after a mock','Correct, wrong and blank on one screen'),('Timed TYT mock exam','A 35-minute mini mock'),('Study by subject and topic','Turkish, social, math, science'),('Track your net and progress','Your recent mocks, subject by subject'),('Countdown to exam day','Daily goal and streak')],
'ar':[('حل أسئلة الفقرة','اقرأ وفكر واختر الخيار الصحيح'),('اعرف سبب خطئك','شرح مختصر بعد كل إجابة'),('حل الرياضيات بالخطوات','الإجابة الصحيحة مع حل مختصر'),('اعرف صافيك بعد التجربة','الصحيح والخطأ والفارغ في شاشة واحدة'),('اختبار TYT تجريبي موقوت','اختبار مصغر مدته 35 دقيقة'),('ادرس حسب المادة والموضوع','التركية والاجتماعيات والرياضيات والعلوم'),('تابع صافيك وتقدمك','تجاربك الأخيرة مادة بمادة'),('عد تنازلي ليوم الامتحان','هدف يومي وسلسلة أيام')]}
ft={'tr-TR':('YKS TYT Deneme','Açıklamalı sorular ve süreli denemeler'),'en-US':('YKS TYT Quiz & Mock Exams','Explained questions and timed mock exams'),'ar':('اختبارات YKS TYT','أسئلة بالشرح واختبارات تجريبية موقوتة')}
for loc,raw in (('tr-TR','tr'),('en-US','en'),('ar','ar')):
    S=f'{R}/build/store_shots/{raw}'
    rtl=loc=='ar'; od=f'{R}/fastlane/metadata/android/{loc}/images'; os.makedirs(od+'/phoneScreenshots',exist_ok=True)
    for i,(f,(t,s)) in enumerate(zip(files,caps[loc]),1):
        frame(f'{S}/{f}.png',t,s,f'{od}/phoneScreenshots/{i:02d}.png',pal,ARB if rtl else LAT,ARR if rtl else LATR,rtl=rtl,lang='ar' if rtl else None,crop_top=0)
    feature(f'{R}/assets/icon/icon.png',ft[loc][0],ft[loc][1],[f'{S}/05_quiz_question.png',f'{S}/06_quiz_wrong_explained.png'],f'{od}/featureGraphic.png',pal,ARB if rtl else LAT,ARR if rtl else LATR,rtl=rtl,lang='ar' if rtl else None)
