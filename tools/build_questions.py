from bank_guard import guard, stable_ids, stable_options  # refuse a build that would lose or rewrite a shipped question
import json, random, sys, os, hashlib


def _seed(text, salt=""):
    """Seed a row's shuffle from its own question text, never its position, so inserting a
    question cannot change the option order of any other row."""
    return int(hashlib.md5((salt + "\x1f" + text).encode("utf-8")).hexdigest()[:12], 16)
sys.path.insert(0, '.')
from content_tr import TR
from content_math import MATH
from content_math2 import M2
from content_tr2 import TR2
from content_sos import SOS
from content_fen import FEN
from gen_bulk import MB, FB
from content_tr3 import TR3
from content_sos2 import SOS2
from content_sos3 import SOS3
from content_sos4 import SOS4
from content_sos5 import SOS5
from content_sos6 import SOS6
from content_sos7 import SOS7
from content_sos8 import SOS8
from content_sos9 import SOS9
from content_math3 import M3
from content_math4 import M4
from content_math5 import M5
from content_math6 import M6
from content_math7 import M7
from content_tr4 import TR4
from content_fen2 import FEN2
from content_fen3 import FEN3
from content_fen4 import FEN4
from content_fen5 import FEN5
from content_fen6 import FEN6
from content_fen7 import FEN7
from content_new1 import FEN_N1, SOS_N1, TR_N1, MATH_N1
from content_new2 import FEN_N2, SOS_N2, TR_N2, MATH_N2
from content_new3 import FEN_N3, SOS_N3, TR_N3, MATH_N3
from content_new4 import FEN_N4, SOS_N4, TR_N4, MATH_N4
from content_new5 import FEN_N5, SOS_N5, TR_N5, MATH_N5
from content_new6 import FEN_N6, SOS_N6, TR_N6, MATH_N6
from content_new7 import FEN_N7, SOS_N7, TR_N7, MATH_N7
from content_new8 import FEN_N8, SOS_N8, TR_N8, MATH_N8
from content_new9 import FEN_N9, SOS_N9, TR_N9, MATH_N9
from content_new10 import FEN_N10, SOS_N10, TR_N10, MATH_N10
from content_new11 import FEN_N11, SOS_N11, TR_N11, MATH_N11
from content_new12 import FEN_N12, SOS_N12, TR_N12, MATH_N12
from content_new13 import FEN_N13, SOS_N13, TR_N13, MATH_N13
from content_new14 import FEN_N14, SOS_N14, TR_N14, MATH_N14
from content_new15 import FEN_N15, SOS_N15, TR_N15, MATH_N15
from content_new16 import FEN_N16, SOS_N16, TR_N16, MATH_N16
from content_new17 import FEN_N17, SOS_N17, TR_N17, MATH_N17
from content_new18 import FEN_N18, SOS_N18, TR_N18, MATH_N18
from content_new19 import FEN_N19, SOS_N19, TR_N19, MATH_N19
from content_new20 import FEN_N20, SOS_N20, TR_N20, MATH_N20
from content_new21 import FEN_N21, SOS_N21, TR_N21, MATH_N21
from content_new22 import FEN_N22, SOS_N22, TR_N22, MATH_N22
from content_new23 import FEN_N23, SOS_N23, TR_N23, MATH_N23
from content_new24 import FEN_N24, SOS_N24, TR_N24, MATH_N24
from content_new25 import FEN_N25, SOS_N25, TR_N25, MATH_N25
from content_new26 import FEN_N26, SOS_N26, TR_N26, MATH_N26
from content_new27 import FEN_N27, SOS_N27, TR_N27, MATH_N27
from content_new28 import FEN_N28, SOS_N28, TR_N28, MATH_N28
from content_new29 import FEN_N29, SOS_N29, TR_N29, MATH_N29
from content_new30 import FEN_N30, SOS_N30, TR_N30, MATH_N30
from content_new31 import FEN_N31, SOS_N31, TR_N31, MATH_N31
from content_new32 import FEN_N32, SOS_N32, TR_N32, MATH_N32
from content_new33 import FEN_N33, SOS_N33, TR_N33, MATH_N33
from content_new34 import FEN_N34, SOS_N34, TR_N34, MATH_N34
from content_new35 import FEN_N35, SOS_N35, TR_N35, MATH_N35
from content_new36 import FEN_N36, SOS_N36, TR_N36, MATH_N36
from content_new37 import FEN_N37, SOS_N37, TR_N37, MATH_N37
from content_new38 import FEN_N38, SOS_N38, TR_N38, MATH_N38
from content_new39 import FEN_N39, SOS_N39, TR_N39, MATH_N39
from content_new40 import FEN_N40, SOS_N40, TR_N40, MATH_N40
from content_new41 import FEN_N41, SOS_N41, TR_N41, MATH_N41
from content_new42 import FEN_N42, SOS_N42, TR_N42, MATH_N42
from content_new43 import FEN_N43, SOS_N43, TR_N43, MATH_N43
from content_new44 import MATH_N44
from content_new45 import MATH_N45
from content_new46 import FEN_N46, SOS_N46, TR_N46, MATH_N46
from content_new47 import FEN_N47, SOS_N47, TR_N47, MATH_N47
from content_new48 import FEN_N48, SOS_N48, TR_N48, MATH_N48
from content_new49 import FEN_N49, SOS_N49, TR_N49, MATH_N49
from content_new50 import FEN_N50, SOS_N50, TR_N50, MATH_N50
from content_new51 import FEN_N51, SOS_N51, TR_N51, MATH_N51
from content_new52 import FEN_N52, SOS_N52, TR_N52, MATH_N52
from content_new53 import FEN_N53, SOS_N53, TR_N53, MATH_N53
from content_new54 import FEN_N54, SOS_N54, TR_N54, MATH_N54
from content_new55 import FEN_N55, SOS_N55, TR_N55, MATH_N55
from content_new56 import FEN_N56, SOS_N56, TR_N56, MATH_N56
from content_new57 import FEN_N57, SOS_N57, TR_N57, MATH_N57
from content_new58 import FEN_N58, SOS_N58, TR_N58, MATH_N58
from content_new59 import FEN_N59, SOS_N59, TR_N59, MATH_N59
from content_new60 import FEN_N60, SOS_N60, TR_N60, MATH_N60
from content_new61 import FEN_N61, SOS_N61, TR_N61, MATH_N61
from content_new62 import FEN_N62, SOS_N62, TR_N62, MATH_N62
from content_new63 import FEN_N63, SOS_N63, TR_N63, MATH_N63
from content_new64 import FEN_N64, SOS_N64, TR_N64, MATH_N64
from content_new65 import FEN_N65, SOS_N65, TR_N65, MATH_N65
from content_new66 import FEN_N66, SOS_N66, TR_N66, MATH_N66
from content_new67 import FEN_N67, SOS_N67, TR_N67, MATH_N67
from content_new68 import FEN_N68, SOS_N68, TR_N68, MATH_N68
from content_new69 import FEN_N69, SOS_N69, TR_N69, MATH_N69
from content_new70 import FEN_N70, SOS_N70, TR_N70, MATH_N70
from content_new71 import FEN_N71, SOS_N71, TR_N71, MATH_N71
from content_new72 import FEN_N72, SOS_N72, TR_N72, MATH_N72
from content_new73 import FEN_N73, SOS_N73, TR_N73, MATH_N73
from content_new74 import FEN_N74, SOS_N74, TR_N74, MATH_N74
from content_new75 import FEN_N75, SOS_N75, TR_N75, MATH_N75
from content_new76 import FEN_N76, SOS_N76, TR_N76, MATH_N76
from content_new77 import FEN_N77, SOS_N77, TR_N77, MATH_N77
from content_new78 import FEN_N78, SOS_N78, TR_N78, MATH_N78
from content_new79 import FEN_N79, SOS_N79, TR_N79, MATH_N79
from content_new80 import FEN_N80, SOS_N80, TR_N80, MATH_N80
from content_new81 import FEN_N81, SOS_N81, TR_N81, MATH_N81
from content_new82 import FEN_N82, SOS_N82, TR_N82, MATH_N82
from content_new83 import FEN_N83, SOS_N83, TR_N83, MATH_N83
from content_new84 import FEN_N84, SOS_N84, TR_N84, MATH_N84
from content_new85 import FEN_N85, SOS_N85, TR_N85, MATH_N85
from content_new86 import FEN_N86, SOS_N86, TR_N86, MATH_N86
from content_new87 import FEN_N87, SOS_N87, TR_N87, MATH_N87
from content_new88 import FEN_N88, SOS_N88, TR_N88, MATH_N88
from content_new89 import FEN_N89, SOS_N89, TR_N89, MATH_N89
from content_new90 import FEN_N90, SOS_N90, TR_N90, MATH_N90
from content_new91 import FEN_N91, SOS_N91, TR_N91, MATH_N91
from content_new92 import FEN_N92, SOS_N92, TR_N92, MATH_N92
from content_new93 import FEN_N93, SOS_N93, TR_N93, MATH_N93
from content_new94 import FEN_N94, SOS_N94, TR_N94, MATH_N94
from content_new95 import FEN_N95, SOS_N95, TR_N95, MATH_N95
from content_new96 import FEN_N96, SOS_N96, TR_N96, MATH_N96
from content_new97 import FEN_N97, SOS_N97, TR_N97, MATH_N97
from content_new98 import FEN_N98, SOS_N98, TR_N98, MATH_N98
from content_new99 import FEN_N99, SOS_N99, TR_N99, MATH_N99
from content_new100 import FEN_N100, SOS_N100, TR_N100, MATH_N100
from content_new101 import FEN_N101, SOS_N101, TR_N101, MATH_N101
from content_new102 import FEN_N102, SOS_N102, TR_N102, MATH_N102
from content_new103 import FEN_N103, SOS_N103, TR_N103, MATH_N103
from content_new104 import FEN_N104, SOS_N104, TR_N104, MATH_N104
from content_new105 import FEN_N105, SOS_N105, TR_N105, MATH_N105
from content_new106 import FEN_N106, SOS_N106, TR_N106, MATH_N106
from content_new107 import FEN_N107, SOS_N107, TR_N107, MATH_N107
from content_new108 import FEN_N108, SOS_N108, TR_N108, MATH_N108
from content_new109 import FEN_N109, SOS_N109, TR_N109, MATH_N109
from content_new110 import FEN_N110, SOS_N110, TR_N110, MATH_N110
from content_new111 import FEN_N111, SOS_N111, TR_N111, MATH_N111
from content_new112 import FEN_N112, SOS_N112, TR_N112, MATH_N112
from content_new113 import FEN_N113, SOS_N113, TR_N113, MATH_N113
from content_new114 import FEN_N114, SOS_N114, TR_N114, MATH_N114
from content_new115 import FEN_N115, SOS_N115, TR_N115, MATH_N115
from content_new116 import FEN_N116, SOS_N116, TR_N116, MATH_N116
from content_new117 import FEN_N117, SOS_N117, TR_N117, MATH_N117
from content_new118 import FEN_N118, SOS_N118, TR_N118, MATH_N118
from content_new119 import FEN_N119, SOS_N119, TR_N119, MATH_N119
from content_new120 import FEN_N120, SOS_N120, TR_N120, MATH_N120
from content_new121 import FEN_N121, SOS_N121, TR_N121, MATH_N121
from content_new122 import FEN_N122, SOS_N122, TR_N122, MATH_N122
from content_new123 import FEN_N123, SOS_N123, TR_N123, MATH_N123
from content_new125 import FEN_N125, SOS_N125, TR_N125, MATH_N125
from content_new126 import FEN_N126, SOS_N126, TR_N126, MATH_N126
from content_new127 import FEN_N127, SOS_N127, TR_N127, MATH_N127
from content_new128 import FEN_N128, SOS_N128, TR_N128, MATH_N128
from content_new129 import FEN_N129, SOS_N129, TR_N129, MATH_N129
from content_new130 import FEN_N130, SOS_N130, TR_N130, MATH_N130
from content_new131 import FEN_N131, SOS_N131, TR_N131, MATH_N131
from content_new132 import FEN_N132, SOS_N132, TR_N132, MATH_N132
from content_new133 import FEN_N133, SOS_N133, TR_N133, MATH_N133
from content_new134 import FEN_N134, SOS_N134, TR_N134, MATH_N134
from content_new135 import FEN_N135, SOS_N135, TR_N135, MATH_N135
from content_new136 import FEN_N136, SOS_N136, TR_N136, MATH_N136
from content_new137 import FEN_N137, SOS_N137, TR_N137, MATH_N137
from content_new138 import FEN_N138, SOS_N138, TR_N138, MATH_N138
from content_new139 import FEN_N139, SOS_N139, TR_N139, MATH_N139
from content_new140 import FEN_N140, SOS_N140, TR_N140, MATH_N140
from content_new141 import FEN_N141, SOS_N141, TR_N141, MATH_N141
from content_new142 import FEN_N142, SOS_N142, TR_N142, MATH_N142
from content_new143 import FEN_N143, SOS_N143, TR_N143, MATH_N143
from content_new144 import FEN_N144, SOS_N144, TR_N144, MATH_N144
from content_new145 import FEN_N145, SOS_N145, TR_N145, MATH_N145
from content_new146 import FEN_N146, SOS_N146, TR_N146, MATH_N146
from content_new147 import FEN_N147, SOS_N147, TR_N147, MATH_N147
from content_new148 import FEN_N148, SOS_N148, TR_N148, MATH_N148
from content_new149 import FEN_N149, SOS_N149, TR_N149, MATH_N149
from content_new150 import FEN_N150, SOS_N150, TR_N150, MATH_N150
from content_new151 import FEN_N151, SOS_N151, TR_N151, MATH_N151
from content_new152 import FEN_N152, SOS_N152, TR_N152, MATH_N152
from content_new153 import FEN_N153, SOS_N153, TR_N153, MATH_N153
from content_new154 import FEN_N154, SOS_N154, TR_N154, MATH_N154
from content_new155 import FEN_N155, SOS_N155, TR_N155, MATH_N155
from content_new156 import FEN_N156, SOS_N156, TR_N156, MATH_N156
from content_new157 import FEN_N157, SOS_N157, TR_N157, MATH_N157
from content_new158 import FEN_N158, SOS_N158, TR_N158, MATH_N158
from content_new159 import FEN_N159, SOS_N159, TR_N159, MATH_N159
from content_new160 import FEN_N160, SOS_N160, TR_N160, MATH_N160
from content_new161 import FEN_N161, SOS_N161, TR_N161, MATH_N161
from content_new162 import FEN_N162, SOS_N162, TR_N162, MATH_N162
from content_new163 import FEN_N163, SOS_N163, TR_N163, MATH_N163
from content_new164 import FEN_N164, SOS_N164, TR_N164, MATH_N164
from content_new165 import FEN_N165, SOS_N165, TR_N165, MATH_N165
from content_new166 import FEN_N166, SOS_N166, TR_N166, MATH_N166
from content_new167 import FEN_N167, SOS_N167, TR_N167, MATH_N167
from content_new168 import FEN_N168, SOS_N168, TR_N168, MATH_N168
from content_new169 import FEN_N169, SOS_N169, TR_N169, MATH_N169
from content_new170 import FEN_N170, SOS_N170, TR_N170, MATH_N170
from content_new171 import FEN_N171, SOS_N171, TR_N171, MATH_N171
from content_new172 import FEN_N172, SOS_N172, TR_N172, MATH_N172
from content_new173 import FEN_N173, SOS_N173, TR_N173, MATH_N173
from content_new174 import FEN_N174, SOS_N174, TR_N174, MATH_N174
from content_new175 import FEN_N175, SOS_N175, TR_N175, MATH_N175
from content_new176 import FEN_N176, SOS_N176, TR_N176, MATH_N176
from content_new177 import FEN_N177, SOS_N177, TR_N177, MATH_N177
from content_new178 import FEN_N178, SOS_N178, TR_N178, MATH_N178
from content_new179 import FEN_N179, SOS_N179, TR_N179, MATH_N179
from content_new180 import FEN_N180, SOS_N180, TR_N180, MATH_N180
from content_new181 import FEN_N181, SOS_N181, TR_N181, MATH_N181
from content_new182 import FEN_N182, SOS_N182, TR_N182, MATH_N182
from content_new183 import FEN_N183, SOS_N183, TR_N183, MATH_N183
from content_new184 import FEN_N184, SOS_N184, TR_N184, MATH_N184
from content_new185 import FEN_N185, SOS_N185, TR_N185, MATH_N185
from content_new186 import FEN_N186, SOS_N186, TR_N186, MATH_N186
from content_new187 import FEN_N187, SOS_N187, TR_N187, MATH_N187
from content_new124 import FEN_N124, SOS_N124, TR_N124, MATH_N124
from content_gen import MATH_GEN
from content_tr5 import TR5
from content_tr6 import TR6
from content_tr7 import TR7
from content_tr8 import TR8
from content_tr9 import TR9
from content_tr10 import TR10
MATH = MATH + M2 + MB + M3 + M4 + M5 + M6 + M7 + MATH_N1 + MATH_N2 + MATH_N3 + MATH_N4 + MATH_N5 + MATH_N6 + MATH_N7 + MATH_N8 + MATH_N9 + MATH_N10 + MATH_N11 + MATH_N12 + MATH_N13 + MATH_N14 + MATH_N15 + MATH_N16 + MATH_N17 + MATH_N18 + MATH_N19 + MATH_N20 + MATH_N21 + MATH_N22 + MATH_N23 + MATH_N24 + MATH_N25 + MATH_N26 + MATH_N27 + MATH_N28 + MATH_N29 + MATH_N30 + MATH_N31 + MATH_N32 + MATH_N33 + MATH_N34 + MATH_N35 + MATH_N36 + MATH_N37 + MATH_N38
TR = TR + TR2 + TR3 + TR4 + TR5 + TR6 + TR7 + TR8 + TR9 + TR10 + TR_N1 + TR_N2 + TR_N3 + TR_N4 + TR_N5 + TR_N6 + TR_N7 + TR_N8 + TR_N9 + TR_N10 + TR_N11 + TR_N12 + TR_N13 + TR_N14 + TR_N15 + TR_N16 + TR_N17 + TR_N18 + TR_N19 + TR_N20 + TR_N21 + TR_N22 + TR_N23 + TR_N24 + TR_N25 + TR_N26 + TR_N27 + TR_N28 + TR_N29 + TR_N30 + TR_N31 + TR_N32 + TR_N33 + TR_N34 + TR_N35 + TR_N36 + TR_N37 + TR_N38 + TR_N41 + TR_N43 + TR_N46 + TR_N47 + TR_N48 + TR_N49 + TR_N50 + TR_N51 + TR_N52 + TR_N53 + TR_N54 + TR_N55 + TR_N56 + TR_N57 + TR_N58 + TR_N59 + TR_N60 + TR_N61 + TR_N62 + TR_N63 + TR_N64 + TR_N65 + TR_N66 + TR_N67 + TR_N68 + TR_N69 + TR_N70 + TR_N71 + TR_N72 + TR_N73 + TR_N74 + TR_N75 + TR_N76 + TR_N77 + TR_N78 + TR_N79 + TR_N80 + TR_N81 + TR_N82 + TR_N83 + TR_N84 + TR_N85 + TR_N86 + TR_N87 + TR_N88 + TR_N89 + TR_N90 + TR_N91 + TR_N92 + TR_N93 + TR_N94 + TR_N95 + TR_N96 + TR_N97 + TR_N98 + TR_N99 + TR_N100 + TR_N101 + TR_N102 + TR_N103 + TR_N104 + TR_N105 + TR_N106 + TR_N107 + TR_N108 + TR_N109 + TR_N110 + TR_N111 + TR_N112 + TR_N113 + TR_N114 + TR_N115 + TR_N116 + TR_N117 + TR_N118 + TR_N119 + TR_N120 + TR_N121 + TR_N122 + TR_N123 + TR_N124 + TR_N125 + TR_N126 + TR_N127 + TR_N128 + TR_N129 + TR_N130 + TR_N131 + TR_N132 + TR_N133 + TR_N134 + TR_N135 + TR_N136 + TR_N137 + TR_N138 + TR_N139 + TR_N140 + TR_N141 + TR_N142 + TR_N143 + TR_N144 + TR_N145 + TR_N146 + TR_N147 + TR_N148 + TR_N149 + TR_N150 + TR_N151 + TR_N152 + TR_N153 + TR_N154 + TR_N155 + TR_N156 + TR_N157 + TR_N158 + TR_N159 + TR_N160 + TR_N161 + TR_N162 + TR_N163 + TR_N164 + TR_N165 + TR_N166 + TR_N167 + TR_N168 + TR_N169 + TR_N170 + TR_N171 + TR_N172 + TR_N173 + TR_N174 + TR_N175 + TR_N176 + TR_N177 + TR_N178 + TR_N179 + TR_N180 + TR_N181 + TR_N182 + TR_N183 + TR_N184 + TR_N185 + TR_N186 + TR_N187
import re
NEW_DUP = (
 "Hz. Muhammed’in doğduğu şehir neresidir",
 "Aşağıdakilerden hangisi kalıtımın temel birimidir", "İnsanda kanın oksijenle zenginleştiği organ", "Bitkilerde suyun kökten yapraklara", "Sürtünmesiz yatay düzlemde sabit hızla giden cisim için aşağıdakilerden hangisi doğrudur", "Bir cismin kütle çekim potansiyel enerjisi", "Sofra tuzunun (NaCl) bağ türü", "Bir elementin atom numarası neyi gösterir", "Düz aynada oluşan görüntü için", "Bir cisme etki eden net kuvvet 0", "Besin zincirinde üreticilerin görevi",
 "Cumhuriyet hangi tarihte ilan", "Harf Devrimi ile Latin harflerine", "Soyadı Kanunu hangi yıl kabul",
 "Türkiye’nin en uzun akarsuyu hangisidir", "Türkiye’nin en yüksek dağı hangisidir", "Türkiye’nin yüzölçümü bakımından",
 "“Her şeyin ilk maddesi sudur”", "Osmanlı Devleti’nin kurucusu kabul edilen bey", "Türkiye’nin en kalabalık nüfuslu",
 "Güzellik ve sanat sorunlarıyla", "Birinci Dünya Savaşı’nı sona erdiren", "İstanbul’un fethi hangi padişah zamanında",
 "Türkiye Büyük Millet Meclisi hangi tarihte",  "Bir atomun çekirdeğinde bulunan yüksüz", "Atomun çekirdeğinde bulunan yüksüz",
 "Aşağıdakilerden hangisi saf madde değil, karışımdır", "pH değeri 3 olan bir çözelti için aşağıdakilerden hangisi söylenebilir",
 "Aşağıdakilerden hangisi DNA’nın yapısında bulunan bazlardan biri değildir", "Hücrede enerji üretiminin gerçekleştiği organel",
 "Hücrede protein sentezinin gerçekleştiği", "Işığın bir ortamdan başka bir ortama geçerken yön değiştirmesine",
 "Elektrik devresinde ampermetre nasıl",
)
def _nd(rows, dup_ok=()):
    return [r for r in rows if not any(r[1].startswith(s) for s in NEW_DUP)]
SOS7 = _nd(SOS7); SOS8 = _nd(SOS8); FEN5 = _nd(FEN5); FEN6 = _nd(FEN6)
from audit_fixes import FIXES
_FIXED = {"n": 0, "miss": []}
def _apply_fixes(rows):
    rows = list(rows)
    for sub, cor, wr in FIXES:
        idx = [i for i, r in enumerate(rows) if sub in r[1]]
        if not idx:
            continue
        if len(idx) > 1:
            _FIXED["miss"].append(("multi", sub)); continue
        t = rows[idx[0]]
        rows[idx[0]] = (t[0], t[1], cor, wr, t[4]) + tuple(t[5:])
        _FIXED["n"] += 1
    return rows
REMOVE_STEMS = (
    "Karışımlardan tuzlu sudan tuzu ayırmak için",
    "Ses dalgalarının hangi ortamda yayılamadığı", "Bitkilerde fotosentezin gerçekleştiği hücre organeli", "pH değeri 3 olan bir çözelti için aşağıdakilerden hangisi doğrudur",
    "“Ali okula giderken yolda eski bir arkadaşıyla",
    "Lozan Barış Antlaşması hangi tarihte", "İstanbul’un fethi hangi padişah döneminde", "Harf Devrimi (yeni Türk harflerinin",
    "Türkiye’nin en büyük gölü aşağıdakilerden", "Güzellik, sanat ve zevk", "İslam’da günlük farz namaz",
    "Aşağıdakilerden hangisi doğru yazılmıştır?",
    "Aşağıdaki sözcüklerin hangisi doğru yazılmıştır?",
    "Aşağıdaki sözcüklerden hangisi doğru yazılmıştır?",
    "“Omuz” sözcüğüne",
    "“Kitap + ı” birleşiminde",
    "Aşağıdaki cümlelerin hangisinde “abartma” vardır?",
    "“Düşünüyorum, öyleyse varım.” sözü",
    "Malazgirt Savaşı (1071) hangi iki devlet",
    "Kütlesi 4 kg olan bir cisme 12 N net kuvvet uygulanırsa ivmesi",
    "Kanı vücuda pompalayan organ",
    "Başlangıç meridyeni (0° boylam)",
    "Bir havuzun 1/3’ü doludur. 40 litre su eklenince",
    "Yarıçapı 5 cm olan bir dairenin çevresi",
    "s(A) = 12, s(B) = 9 ve s(A ∩ B) = 4 ise",
    "6 kişilik bir gruptan 2 kişilik",
    "Birbirine 360 km uzaklıktaki iki şehirden",
    "“Keşke daha erken çalışsaydım.”",
    "|-7| + |3| - |-2|",
    "f(x) = 2x + 3 olduğuna göre f(f(1))",
)
_AUDIT = {"removed": 0}
def _prune(rows, stem_i=1, longcap=2):
    """Audit filter: drop listed stems, then cap template families (same stem
    once numbers are masked) so near-identical variants are not filler."""
    out, fam = [], {}
    for r in rows:
        stem = r[stem_i]
        if any(stem.startswith(s) for s in REMOVE_STEMS):
            _AUDIT["removed"] += 1
            continue
        key = re.sub(r"[\d.,]+", "#", re.sub(r"[−-]", "-", stem.lower()))
        cap = 1 if len(key) < 34 else longcap
        if fam.get(key, 0) >= cap:
            _AUDIT["removed"] += 1
            continue
        fam[key] = fam.get(key, 0) + 1
        out.append(r)
    return out
def _dedupe(rows, ans):
    seen, keep = set(), []
    for r in rows:
        k = (r[1], r[ans])
        if k in seen:
            continue
        seen.add(k)
        keep.append(r)
    return keep
_M7D = [r for r in M7 if r[1].startswith(('Taban uzunluğu 10 cm, bu tabana','Bir sayının 3 katının 5 fazlası 29','Bir torbada 3 kırmızı ve 5 mavi top','Yarıçapı 6 cm olan çemberin','Bir ikizkenar üçgende taban açılarından','3 işçi bir işi 8 günde'))]
MATH = [r for r in MATH if not any(r is x for x in _M7D)]
MATH = _prune(_dedupe(MATH, 3))
MATH = _dedupe(MATH + MATH_GEN + MATH_N44 + MATH_N45, 3)
TR = _prune(_apply_fixes(_dedupe(TR, 2))) + TR_N40 + TR_N42
L = "ABCDE"
out = []
for i, (topic, stem, ok, wrong, expl) in enumerate(TR, 1):
    assert len(wrong) == 4 and ok not in wrong and len(set(wrong)) == 4, stem
    opts = [ok] + wrong
    random.Random(_seed(stem, "tr")).shuffle(opts)
    out.append(dict(id=f"tr{i:03d}", subject="turkce", topic=topic, q=stem, options=opts, answer=opts.index(ok), explanation=expl))
for i, (topic, stem, opts, val, expl) in enumerate(MATH, 1):
    assert val in opts, (stem, val, opts)
    assert len(opts) == 5 and len(set(opts)) == 5
    out.append(dict(id=f"mt{i:03d}", subject="matematik", topic=topic, q=stem, options=opts, answer=opts.index(val), explanation=expl))
for key, pre, bank in (("sosyal","sb",_prune(_apply_fixes(_dedupe(SOS + SOS2 + SOS3 + SOS4 + SOS5 + SOS6 + SOS7 + SOS8 + SOS9 + SOS_N1 + SOS_N2 + SOS_N3 + SOS_N4 + SOS_N5 + SOS_N6 + SOS_N7 + SOS_N8 + SOS_N9 + SOS_N10 + SOS_N11 + SOS_N12 + SOS_N13 + SOS_N14 + SOS_N15 + SOS_N16 + SOS_N17 + SOS_N18 + SOS_N19 + SOS_N20 + SOS_N21 + SOS_N22 + SOS_N23 + SOS_N24 + SOS_N25 + SOS_N26 + SOS_N27 + SOS_N28 + SOS_N29 + SOS_N30 + SOS_N31 + SOS_N32 + SOS_N33 + SOS_N34 + SOS_N35 + SOS_N36 + SOS_N37 + SOS_N38 + SOS_N41 + SOS_N43 + SOS_N46 + SOS_N47 + SOS_N48 + SOS_N49 + SOS_N50 + SOS_N51 + SOS_N52 + SOS_N53 + SOS_N54 + SOS_N55 + SOS_N56 + SOS_N57 + SOS_N58 + SOS_N59 + SOS_N60 + SOS_N61 + SOS_N62 + SOS_N63 + SOS_N64 + SOS_N65 + SOS_N66 + SOS_N67 + SOS_N68 + SOS_N69 + SOS_N70 + SOS_N71 + SOS_N72 + SOS_N73 + SOS_N74 + SOS_N75 + SOS_N76 + SOS_N77 + SOS_N78 + SOS_N79 + SOS_N80 + SOS_N81 + SOS_N82 + SOS_N83 + SOS_N84 + SOS_N85 + SOS_N86 + SOS_N87 + SOS_N88 + SOS_N89 + SOS_N90 + SOS_N91 + SOS_N92 + SOS_N93 + SOS_N94 + SOS_N95 + SOS_N96 + SOS_N97 + SOS_N98 + SOS_N99 + SOS_N100 + SOS_N101 + SOS_N102 + SOS_N103 + SOS_N104 + SOS_N105 + SOS_N106 + SOS_N107 + SOS_N108 + SOS_N109 + SOS_N110 + SOS_N111 + SOS_N112 + SOS_N113 + SOS_N114 + SOS_N115 + SOS_N116 + SOS_N117 + SOS_N118 + SOS_N119 + SOS_N120 + SOS_N121 + SOS_N122 + SOS_N123 + SOS_N124 + SOS_N125 + SOS_N126 + SOS_N127 + SOS_N128 + SOS_N129 + SOS_N130 + SOS_N131 + SOS_N132 + SOS_N133 + SOS_N134 + SOS_N135 + SOS_N136 + SOS_N137 + SOS_N138 + SOS_N139 + SOS_N140 + SOS_N141 + SOS_N142 + SOS_N143 + SOS_N144 + SOS_N145 + SOS_N146 + SOS_N147 + SOS_N148 + SOS_N149 + SOS_N150 + SOS_N151 + SOS_N152 + SOS_N153 + SOS_N154 + SOS_N155 + SOS_N156 + SOS_N157 + SOS_N158 + SOS_N159 + SOS_N160 + SOS_N161 + SOS_N162 + SOS_N163 + SOS_N164 + SOS_N165 + SOS_N166 + SOS_N167 + SOS_N168 + SOS_N169 + SOS_N170 + SOS_N171 + SOS_N172 + SOS_N173 + SOS_N174 + SOS_N175 + SOS_N176 + SOS_N177 + SOS_N178 + SOS_N179 + SOS_N180 + SOS_N181 + SOS_N182 + SOS_N183 + SOS_N184 + SOS_N185 + SOS_N186 + SOS_N187, 2))) + SOS_N39 + SOS_N42),("fen","fn",_prune(_dedupe(FEN + FEN2 + FEN3 + FEN4 + FEN5 + FEN6 + FEN7 + FEN_N1 + FEN_N2 + FEN_N3 + FEN_N4 + FEN_N5 + FEN_N6 + FEN_N7 + FEN_N8 + FEN_N9 + FEN_N10 + FEN_N11 + FEN_N12 + FEN_N13 + FEN_N14 + FEN_N15 + FEN_N16 + FEN_N17 + FEN_N18 + FEN_N19 + FEN_N20 + FEN_N21 + FEN_N22 + FEN_N23 + FEN_N24 + FEN_N25 + FEN_N26 + FEN_N27 + FEN_N28 + FEN_N29 + FEN_N30 + FEN_N31 + FEN_N32 + FEN_N33 + FEN_N34 + FEN_N35 + FEN_N36 + FEN_N37 + FEN_N41 + FEN_N43 + FEN_N46 + FEN_N47 + FEN_N48 + FEN_N49 + FEN_N50 + FEN_N51 + FEN_N52 + FEN_N53 + FEN_N54 + FEN_N55 + FEN_N56 + FEN_N57 + FEN_N58 + FEN_N59 + FEN_N60 + FEN_N61 + FEN_N62 + FEN_N63 + FEN_N64 + FEN_N65 + FEN_N66 + FEN_N67 + FEN_N68 + FEN_N69 + FEN_N70 + FEN_N71 + FEN_N72 + FEN_N73 + FEN_N74 + FEN_N75 + FEN_N76 + FEN_N77 + FEN_N78 + FEN_N79 + FEN_N80 + FEN_N81 + FEN_N82 + FEN_N83 + FEN_N84 + FEN_N85 + FEN_N86 + FEN_N87 + FEN_N88 + FEN_N89 + FEN_N90 + FEN_N91 + FEN_N92 + FEN_N93 + FEN_N94 + FEN_N95 + FEN_N96 + FEN_N97 + FEN_N98 + FEN_N99 + FEN_N100 + FEN_N101 + FEN_N102 + FEN_N103 + FEN_N104 + FEN_N105 + FEN_N106 + FEN_N107 + FEN_N108 + FEN_N109 + FEN_N110 + FEN_N111 + FEN_N112 + FEN_N113 + FEN_N114 + FEN_N115 + FEN_N116 + FEN_N117 + FEN_N118 + FEN_N119 + FEN_N120 + FEN_N121 + FEN_N122 + FEN_N123 + FEN_N124 + FEN_N125 + FEN_N126 + FEN_N127 + FEN_N128 + FEN_N129 + FEN_N130 + FEN_N131 + FEN_N132 + FEN_N133 + FEN_N134 + FEN_N135 + FEN_N136 + FEN_N137 + FEN_N138 + FEN_N139 + FEN_N140 + FEN_N141 + FEN_N142 + FEN_N143 + FEN_N144 + FEN_N145 + FEN_N146 + FEN_N147 + FEN_N148 + FEN_N149 + FEN_N150 + FEN_N151 + FEN_N152 + FEN_N153 + FEN_N154 + FEN_N155 + FEN_N156 + FEN_N157 + FEN_N158 + FEN_N159 + FEN_N160 + FEN_N161 + FEN_N162 + FEN_N163 + FEN_N164 + FEN_N165 + FEN_N166 + FEN_N167 + FEN_N168 + FEN_N169 + FEN_N170 + FEN_N171 + FEN_N172 + FEN_N173 + FEN_N174 + FEN_N175 + FEN_N176 + FEN_N177 + FEN_N178 + FEN_N179 + FEN_N180 + FEN_N181 + FEN_N182 + FEN_N183 + FEN_N184 + FEN_N185 + FEN_N186 + FEN_N187, 2)) + FEN_N38 + FEN_N39 + FEN_N42)):
    for i, (topic, stem, ok, wrong, expl) in enumerate(bank, 1):
        assert len(wrong) == 4 and ok not in wrong and len(set(wrong)) == 4, stem
        opts = [ok] + wrong
        random.Random(_seed(stem, key)).shuffle(opts)
        out.append(dict(id=f"{pre}{i:03d}", subject=key, topic=topic, q=stem, options=opts, answer=opts.index(ok), explanation=expl))
FB = _prune(FB, longcap=1)
for i, (topic, stem, opts, val, expl) in enumerate(FB, 1):
    assert val in opts and len(opts) == 5 and len(set(opts)) == 5, stem
    out.append(dict(id=f"fg{i:03d}", subject="fen", topic=topic, q=stem, options=opts, answer=opts.index(val), explanation=expl))
ids = [q['id'] for q in out]; assert len(ids) == len(set(ids))
for _q in out:
    if len(_q['explanation'].strip())<=12:
        _q['explanation']=_q['explanation'].strip()+' Doğru cevap: '+str(_q['options'][_q['answer']])+'.'
out = stable_ids('../assets/data/questions.json', out)
out = stable_options('../assets/data/questions.json', out)

# ---- proposal first, then the measurement, then a flag ---------------------
# The shipped bank at assets/data/questions.json is the source of truth and is verified
# by the gates; this build does not write it. What it produces is a PROPOSAL, written to
# build/ with a sidecar report of the length cue, so a row can be reviewed and added by
# hand. The measurement flags the proposal rather than suppressing it: a tool that refuses
# before writing gives nobody anything to inspect.
SCRATCH = os.environ.get('QUESTIONS_SCRATCH', '../build/proposed_questions.json')
os.makedirs(os.path.dirname(SCRATCH), exist_ok=True)
json.dump(out, open(SCRATCH, 'w'), ensure_ascii=False, indent=1)

_blob = json.dumps(out, ensure_ascii=False, indent=1).encode()
import hashlib as _h
POP = f'{len(out)} rows, md5 {_h.md5(_blob).hexdigest()[:8]}'

def _cue(rows):
    by = {}
    for q in rows:
        lens = [len(str(o)) for o in q['options']]
        mx = max(lens)
        b = by.setdefault(q['subject'], [0, 0])
        if lens.count(mx) == 1:
            b[0] += 1
            if lens[q['answer']] == mx:
                b[1] += 1
    return by

report, fail = [], []
for _subj, (_uniq, _kl) in sorted(_cue(out).items()):
    _p = 1.0 / 5
    if _uniq < 20:
        report.append(dict(subject=_subj, uniq=_uniq, key_longest=_kl, verdict='UNJUDGED', population=POP))
        continue
    _mult = (_kl / _uniq) / _p
    _verdict = 'CEILING' if _mult > 1.5 else ('FLOOR' if _mult < 0.5 else 'ok')
    report.append(dict(subject=_subj, uniq=_uniq, key_longest=_kl,
                       share=round(100 * _kl / _uniq, 1), multiple=round(_mult, 2),
                       ceiling=1.5, floor=0.5, verdict=_verdict, population=POP))
    print(f"cue {_subj}: {_kl} of {_uniq} unique-longest rows key-longest = {100*_kl/_uniq:.1f}% = {_mult:.2f}x chance ({_verdict}) [measured on {POP}]")
    if _verdict != 'ok':
        fail.append(f'{_subj} at {_mult:.2f}x')
json.dump(dict(proposal=SCRATCH, subjects=report), open(SCRATCH + '.report.json', 'w'), ensure_ascii=False, indent=1)
print(f'proposal written to {SCRATCH}; assets/data/questions.json was not touched')
if fail:
    print('FLAGGED: the proposal is outside the band in ' + ', '.join(fail)
          + '. It is a proposal, not the bank - review the rows, do not widen the band.')
    raise SystemExit(1)
