"""Dicionários de apoio: nomes comerciais/populares e classes terapêuticas.

As classes servem para o Agente de Interações: as bulas costumam citar a CLASSE
("anti-inflamatórios", "anticoagulantes") e não o nome de cada remédio.
Os termos de CLASSES foram conferidos nas seções 4 ("O que devo saber antes de usar")
e 3 ("Quando não devo usar") das bulas reais da base. A busca é por PREFIXO de palavra
(normalizado, sem acento), então "tiazid" pega "tiazidas", "tiazídico", "tiazídicos".
⚠️ Revisar/expandir com a equipe conforme novos medicamentos entrarem na base.
"""

# nome comercial / popular / grafia alternativa  ->  nome na base (= nome do arquivo da bula)
# Marcas: só remédios de UM princípio ativo; marcas de combinações (ex.: Dorflex) ficam de fora de propósito.
# Exceção: quando a bula de uma combinação está na base e nenhuma outra bula tem aqueles princípios ativos,
# os nomes deles levam a ela (senão ninguém consegue perguntar sobre ela pelo nome do remédio).
APELIDOS = {
    # dipirona
    "novalgina": "dipirona", "dipirona sodica": "dipirona", "dipirona monoidratada": "dipirona",
    "metamizol": "dipirona", "anador": "dipirona", "magnopyrol": "dipirona",
    # paracetamol
    "tylenol": "paracetamol", "acetaminofeno": "paracetamol", "acetaminofen": "paracetamol",
    "dorico": "paracetamol",
    # ibuprofeno
    "advil": "ibuprofeno", "alivium": "ibuprofeno", "buscofem": "ibuprofeno", "motrin": "ibuprofeno",
    # ácido acetilsalicílico
    "aas": "acido acetilsalicilico", "aspirina": "acido acetilsalicilico",
    "acido acetil salicilico": "acido acetilsalicilico", "ecasil": "acido acetilsalicilico",
    "somalgin": "acido acetilsalicilico",
    # losartana
    "cozaar": "losartana", "losartana potassica": "losartana", "losartan": "losartana",
    "aradois": "losartana", "corus": "losartana",
    # enalapril
    "renitec": "enalapril", "maleato de enalapril": "enalapril", "eupressin": "enalapril",
    # captopril
    "capoten": "captopril", "captosen": "captopril", "lopril": "captopril",
    # metformina
    "glifage": "metformina", "cloridrato de metformina": "metformina", "glucoformin": "metformina",
    # sinvastatina
    "zocor": "sinvastatina", "simvastatina": "sinvastatina", "sinvascor": "sinvastatina",
    "vaslip": "sinvastatina",
    # omeprazol
    "losec": "omeprazol", "peprazol": "omeprazol", "gastrium": "omeprazol",
    # amoxicilina
    "amoxil": "amoxicilina", "novocilin": "amoxicilina", "amoxicilina tri-hidratada": "amoxicilina",
    # varfarina
    "marevan": "varfarina", "coumadin": "varfarina", "varfarina sodica": "varfarina",
    "warfarina": "varfarina", "warfarin": "varfarina",
    # clopidogrel
    "plavix": "clopidogrel", "iscover": "clopidogrel", "bissulfato de clopidogrel": "clopidogrel",
    # levotiroxina
    "puran t4": "levotiroxina", "euthyrox": "levotiroxina", "synthroid": "levotiroxina",
    "levoid": "levotiroxina", "levotiroxina sodica": "levotiroxina",
    # hidroclorotiazida
    "clorana": "hidroclorotiazida", "drenol": "hidroclorotiazida", "hctz": "hidroclorotiazida",
    # bulas de marca na base: o nome do princípio ativo leva à bula da marca
    "salbutamol": "aerolin", "sulfato de salbutamol": "aerolin",
    "mecobalamina": "ativb",
    "atentah": "atomoxetina", "cloridrato de atomoxetina": "atomoxetina",
    "bisoprolol": "concor", "hemifumarato de bisoprolol": "concor",
    "prednisona": "corticorten",
    "cetoprofeno": "fenbip",
    "ciclobenzaprina": "musculare", "cloridrato de ciclobenzaprina": "musculare",
    "nafazolina": "neosoro", "cloridrato de nafazolina": "neosoro",
    "levodropropizina": "percof",
    "drospirenona": "drospirenona+etinilestradiol", "etinilestradiol": "drospirenona+etinilestradiol",
    "drospirenona e etinilestradiol": "drospirenona+etinilestradiol",
    "drospirenona + etinilestradiol": "drospirenona+etinilestradiol",
    "yaz": "drospirenona+etinilestradiol",   # mesma composição da bula (3 mg + 0,02 mg)
    "prometazina": "profergan", "cloridrato de prometazina": "profergan",
    "passiflora": "seakalm", "passiflora incarnata": "seakalm",
    "trifolium pratense": "climatrix",
    # grafias dos genéricos da base
    "cetorolaco": "trometamol cetorolaco", "cetorolaco de trometamol": "trometamol cetorolaco",
    "sumatriptana": "succinato de sumatriptana",
    "rosuvastatina": "rosuvastatina calcica",
    "carbonato de litio": "litio",
    "cloridrato de duloxetina": "duloxetina", "cloridrato de clonidina": "clonidina",
    "cloridrato de ondansetrona": "ondansetrona", "hemifumarato de quetiapina": "quetiapina",
    "cloridrato de tramadol": "tramadol",
}

# medicamento -> termos que uma OUTRA bula pode usar para se referir a ele
CLASSES = {
    "dipirona": ["dipirona", "metamizol", "analgésico", "antitérmic",
                 "pirazolon", "pirazolid"],
    "paracetamol": ["paracetamol", "acetaminofeno", "acetaminofen"],
    "ibuprofeno": ["ibuprofeno", "anti-inflamató", "antiinflamató", "anti -inflamató", "aine"],
    "acido acetilsalicilico": ["ácido acetilsalicílico", "acido acetilsalicilico", "aas", "salicilato",
                               "anti-inflamató", "antiagregante", "antiplaquetá",
                               "inibidores da agregação plaquetária"],
    "losartana": ["losartana", "anti-hipertensiv", "antagonista",
                  "bloqueador do receptor da angiotensina", "bloqueadores dos receptores de angiotensina",
                  "antagonistas do receptor da angiotensina", "antagonistas dos receptores de angiotensina"],
    "enalapril": ["enalapril", "anti-hipertensiv", "inibidores da eca", "inibidor da eca",
                  "inibidores da enzima conversora", "ieca"],
    "captopril": ["captopril", "anti-hipertensiv", "inibidores da eca", "inibidor da eca",
                  "inibidores da enzima conversora", "ieca"],
    "hidroclorotiazida": ["hidroclorotiazida", "diurético", "tiazid", "anti-hipertensiv"],
    "metformina": ["metformina", "antidiabétic", "hipoglicemiante", "biguanida"],
    "sinvastatina": ["sinvastatina", "estatina", "inibidores da hmg-coa", "hipolipemiante"],
    "omeprazol": ["omeprazol", "inibidores da bomba de prótons", "inibidor da bomba de prótons",
                  "inibidor de bomba de prótons", "inibidores de bomba de prótons"],
    "amoxicilina": ["amoxicilina", "antibiótico", "penicilin", "aminopenicilina", "betalactâmic"],
    "varfarina": ["varfarina", "anticoagulante", "cumarínic", "antagonistas da vitamina k"],
    "clopidogrel": ["clopidogrel", "antiagregante", "antiplaquetá", "tienopiridin",
                    "inibidores da agregação plaquetária"],
    "levotiroxina": ["levotiroxina", "hormônio tireoidiano", "hormônios tireoidianos",
                     "hormônio da tireoide", "hormônios da tireoide", "tiroxina"],
}

_AINE = ["anti-inflamató", "antiinflamató", "anti -inflamató", "aine"]
_CORTICOIDE = ["corticoide", "corticosteroide", "corticosteróide", "glicocorticoide"]
_PARACETAMOL = CLASSES["paracetamol"]

# Bulas que entraram depois do MVP. Mesmo critério: os termos de classe foram conferidos nas seções 3 e 4
# das bulas da base (termo de classe sem nenhuma ocorrência ficou de fora; o nome do princípio ativo fica sempre).
CLASSES |= {
    "aerofrin": ["salbutamol", "broncodilatador", "agonistas beta", "beta 2"],
    "aerolin": ["salbutamol", "broncodilatador", "agonistas beta", "beta 2"],
    "alginac": ["diclofenaco", *_AINE, "cianocobalamina", "piridoxina", "tiamina", "vitamina b"],
    "ativb": ["mecobalamina", "cobalamina", "vitamina b12"],
    "atomoxetina": ["atomoxetina"],
    "belspan": ["escopolamina", "butilbrometo", "antiespasmódic", "anticolinérgic", "dipirona", "metamizol",
                "pirazolon"],
    "bilastina": ["bilastina", "anti-histamínic", "antihistamínic"],
    "budesonida": ["budesonida", *_CORTICOIDE],
    "climatrix": ["trifolium", "isoflavona"],
    "clonidina": ["clonidina", "anti-hipertensiv"],
    "concor": ["bisoprolol", "betabloqueador", "beta-bloqueador", "bloqueadores beta", "anti-hipertensiv"],
    "corticorten": ["prednisona", *_CORTICOIDE],
    "doxiciclina": ["doxiciclina", "tetraciclina", "antibiótico"],
    "drospirenona+etinilestradiol": ["drospirenona", "etinilestradiol", "contraceptiv", "anticoncepcion",
                                     "estrogênio", "estrógeno"],
    "duloxetina": ["duloxetina", "antidepressiv", "recaptação de serotonina", "isrs", "irsn", "serotoninérgic"],
    "expec": ["oxomemazina", "guaifenesina", "iodeto de potássio", "anti-histamínic", "fenotiazin"],
    "fenbip": ["cetoprofeno", *_AINE],
    "litio": ["lítio"],
    "musculare": ["ciclobenzaprina", "relaxante muscular", "relaxantes musculares"],
    "neopiridin": ["benzocaína", "cetilpiridínio", "anestésicos locais"],
    "neosoro": ["nafazolina"],
    "nimesulida": ["nimesulida", *_AINE],
    "ondansetrona": ["ondansetrona", "antiemétic"],
    "percof": ["levodropropizina", "antitussígen"],
    "perfenol": [*_PARACETAMOL, "clorfeniramina", "fenilefrina", "anti-histamínic"],
    "perfenol multi": [*_PARACETAMOL, "fenilefrina", "carbinoxamina", "anti-histamínic"],
    "prednisolona": ["prednisolona", *_CORTICOIDE],
    "profergan": ["prometazina", "fenotiazin", "anti-histamínic", "sedativ", "depressores do snc"],
    "quetiapina": ["quetiapina", "antipsicótic", "neuroléptic"],
    "rosuvastatina calcica": ["rosuvastatina", "estatina"],
    "seakalm": ["passiflora", "fitoterápic", "sedativ"],
    "secnidazol": ["secnidazol", "imidazólic"],
    "sepurin": ["metenamina", "metiltionínio"],
    "succinato de sumatriptana": ["sumatriptana", "triptana"],
    "toragesic": ["cetorolaco", *_AINE],
    "tramadol": ["tramadol", "opioide", "opióide", "analgésico"],
    "trometamol cetorolaco": ["cetorolaco", *_AINE],
    "tylenol": _PARACETAMOL,
    "tylenol sinus": [*_PARACETAMOL, "pseudoefedrina"],
}

# termos de classe genéricos demais: só contam como interação se aparecerem perto de palavras de risco
TERMOS_FRACOS = {"analgésico", "antitérmic", "antagonista", "anti-hipertensiv", "antibiótico", "aine", "aas",
                 # aparecem muito fora de contexto de interação (ex.: "use junto com corticosteroides" na asma)
                 "corticoide", "corticosteroide", "corticosteróide", "glicocorticoide", "antidepressiv", "anti-histamínic", "sedativ",
                 "fitoterápic", "contraceptiv", "estrogênio", "vitamina b", "broncodilatador", "anticolinérgic",
                 "opioide", "opióide"}

# Nomes comerciais vistos nas fotos reais de caixas (#18)
APELIDOS.update({"ibuvix": "ibuprofeno", "cimelide": "nimesulida", "carbolitium": "litio"})
