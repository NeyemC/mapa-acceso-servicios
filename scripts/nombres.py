"""Deja legibles los nombres de colegios y jardines, que las fuentes traen en mayúsculas, sin tildes y con abreviaturas."""
import re

MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y", "al"}
SIGLAS = {"CECI"}
# Correcciones de nombres completos: abreviaturas y errores de digitación evidentes.
COMPLETOS = {
    "ESC.EDUC.GRAL.BAS.Y DES.ART.VIOLETA PARRA": "Escuela de Educación General Básica y Desarrollo Artístico Violeta Parra",
    "ESCUELA AUDIMED LOS AROMOS": "Escuela Audimed Los Aromos",
    "LICEO LIBERT. GRAL.BERNARDO O´HIGGINS": "Liceo Libertador General Bernardo O'Higgins",
    "LICEO BICENTENARIO DOMINGO SANTA MARIA DE IQQ.": "Liceo Bicentenario Domingo Santa María de Iquique",
    "LICEO PDTE. ANIBAL PINTO GARMENDIA.": "Liceo Presidente Aníbal Pinto Garmendia",
    "LICEO S.S JUAN PABLO SEGUNDO": "Liceo S. S. Juan Pablo Segundo",
    "COLEGIO DEPORTIVO TEC. PROF. ELENA DUVAUCHELLE CABEZON": "Colegio Deportivo Técnico Profesional Elena Duvauchelle Cabezón",
    "COLEGIO LATIONOAMERICANO LAS PARINAS": "Colegio Latinoamericano Las Parinas",
    "JARDIN INFANTIL HISPANO BRITANICO S. A.": "Jardín Infantil Hispano Británico",
    "J.I.SAINT MARGARET ROSE GARDEN": "Jardín Infantil Saint Margaret Rose Garden",
    "J. I. ANATIRI": "Jardín Infantil Anatiri",
    "J.S.R. CALETA SAN MARCOS": "J. S. R. Caleta San Marcos",
    "S.C. ESTRELLITAS": "Sala Cuna Estrellitas",
    "S.C. SONRISAS DE BEBÉ": "Sala Cuna Sonrisas de Bebé",
    "JARDIN INFANTIL D`STEPHANO": "Jardín Infantil D'Stephano",
    "IKE - IKE": "Ike-Ike",
}
TILDES = {
    "tarapaca": "tarapacá", "espana": "españa", "britanico": "británico", "ingles": "inglés", "jesus": "jesús", "maria": "maría",
    "republica": "república", "corazon": "corazón", "simon": "simón", "bolivar": "bolívar", "martin": "martín", "basica": "básica",
    "sebastian": "sebastián", "jardin": "jardín", "condores": "cóndores", "angel": "ángel", "placido": "plácido", "azucar": "azúcar",
    "rocio": "rocío", "nusta": "ñusta", "arcoiris": "arcoíris",
}


def legible(nombre: str) -> str:
    """Los nombres que ya vienen con minúsculas, como los del Minsal, quedan igual."""
    if nombre != nombre.upper():
        return nombre
    if nombre in COMPLETOS:
        return COMPLETOS[nombre]
    salida = []
    for i, palabra in enumerate(nombre.split()):
        p = TILDES.get(palabra.lower(), palabra.lower())
        if palabra in SIGLAS:
            p = palabra
        elif i == 0 or p not in MINUSCULAS:
            p = re.sub(r"(^|-)(\w)", lambda m: m[1] + m[2].upper(), p)
        salida.append(p)
    # "Las", "Los" y "El" van con mayúscula cuando parten el nombre propio.
    return re.sub(r"^(Colegio|Escuela|Liceo|Jardín Infantil) (las|los|el|la) ", lambda m: f"{m[1]} {m[2].capitalize()} ", " ".join(salida))
