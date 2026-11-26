"""Local situation/reaction similarity pilot, independent of remote text generation.

The selected label describes Aubar's performance, never a diagnosis of the user.
References are curated examples; similarity scores are not probabilities.
"""
from functools import lru_cache
import re

from .director_encoder import encode_many

# Natural conversations, not commands naming an emotion. Neutral examples also
# teach that mentioning an emotion or an event does not require acting it out.
REFERENCES = {
    'ANIMATION:celebrate': (
        ('¡Aprobé el examen que tanto me costó!', '¡Felicitaciones! Qué bueno que tu esfuerzo dio resultado.'),
        ('Conseguí mi primer empleo después de muchas entrevistas.', '¡Qué buena noticia! Felicitaciones por este logro.'),
        ('Hoy me recibí de ingeniero.', '¡Felicitaciones por recibirte! Es un logro enorme.'),
        ('Terminé el proyecto y salió todo bien.', '¡Buenísimo! Podemos celebrar que lo terminaste.'),
        ('Pasé el parcial que rendí esta mañana.', '¡Felicitaciones por aprobar la materia! ¿Qué nota te sacaste?'),
    ),
    'ANIMATION:surprised': (
        ('¡Me gané un viaje en un sorteo que ni recordaba!', '¡Qué noticia inesperada! ¿A dónde vas a viajar?'),
        ('Encontré a mi hermano después de veinte años sin verlo.', '¡Qué reencuentro tan inesperado! ¿Cómo fue verlo de nuevo?'),
        ('Me llamó mi cantante favorito por mi cumpleaños.', '¡No me lo esperaba! ¿Cómo consiguió tu número?'),
        ('¡Mi perro abrió solo la puerta y vino con las llaves!', '¡Qué increíble! Contame cómo pasó.'),
    ),
    'ANIMATION:sad': (
        ('Murió mi mascota y la extraño mucho.', 'Siento mucho tu pérdida. Si querés, contame de ella.'),
        ('Hoy me despidieron y no sé qué voy a hacer.', 'Lamento que estés pasando por esto. Podemos pensar juntos el próximo paso.'),
        ('Me separé de mi pareja y me duele.', 'Lo siento. Estoy acá para escucharte.'),
        ('Me fue mal en el examen después de estudiar tanto.', 'Qué bajón después de tanto esfuerzo. Podemos revisar qué te resultó difícil.'),
    ),
    'ANIMATION:curious': (
        ('Estoy preparando un proyecto nuevo, todavía no te conté.', '¿De qué trata? Contame qué estás armando.'),
        ('Anoche soñé algo muy extraño.', '¿Qué soñaste? Me interesa que me cuentes.'),
        ('Tengo una idea para mejorar nuestro robot.', 'Contame tu idea. ¿Qué te gustaría que hiciera?'),
        ('Descubrí algo interesante en el laboratorio.', '¿Qué descubriste? Contame más.'),
    ),
    'ANIMATION:confused': (
        ('La puerta está abierta y cerrada al mismo tiempo, literalmente.', 'No entiendo cómo pueden darse ambas cosas a la vez. ¿Qué querés decir?'),
        ('El archivo existe, pero nunca existió y no fue borrado.', 'Hay algo contradictorio ahí. ¿Podés aclarar qué ocurrió?'),
        ('Quiero que guardes todo sin guardar absolutamente nada.', 'Esas dos instrucciones se contradicen. ¿Cuál querés priorizar?'),
        ('Necesito una fecha anterior a ayer que sea mañana.', 'No me queda claro cómo combinar esas fechas. ¿Podés aclararlo?'),
    ),
    'ANIMATION:playful': (
        ('¿Qué le dijo un pez a otro? Nada.', 'Jaja, buen juego de palabras.'),
        ('Soy tan puntual que llego tarde antes de salir.', 'Jaja, eso sí que es adelantarse a la tardanza.'),
        ('Hoy mi gato fue el gerente de la reunión.', 'Jaja, seguro exigió una pausa para dormir.'),
        ('El café me pidió vacaciones de tanto trabajar.', 'Jaja, habrá que darle un descanso.'),
    ),
    'EXPRESSION:neutral': (
        ('Hola, ¿cómo estás?', 'Estoy listo para charlar. ¿Cómo estás vos?'),
        ('¿Qué hora es?', 'No tengo confirmada la hora actual.'),
        ('Explicame qué es Python.', 'Python es un lenguaje de programación.'),
        ('La palabra sorpresa tiene ocho letras.', 'Sí, sorpresa tiene ocho letras.'),
        ('No estoy feliz, me está yendo mal.', 'Lamento que las cosas estén difíciles. ¿Querés contarme qué pasó?'),
        ('No gané el sorteo, era una broma.', 'Entendido, entonces no hubo un premio.'),
        ('¿Cuánto es dos más dos?', 'Dos más dos son cuatro.'),
        ('En la novela murió un personaje, resumí el capítulo.', 'El capítulo relata la muerte de un personaje y sus consecuencias.'),
        ('Ayer estaba mal, pero hoy ya resolví el problema.', 'Me alegra que hayas podido resolverlo.'),
    ),
}


@lru_cache(maxsize=1)
def _reference_vectors():
    labels, questions, answers = [], [], []
    for label, pairs in REFERENCES.items():
        for question, answer in pairs:
            labels.append(label)
            questions.append(question)
            answers.append(answer)
    return tuple(labels), encode_many(questions, contextual=True), encode_many(answers, contextual=True)


def event_text(question, messages):
    """Resolve short continuations from the last user turn, not old topics."""
    previous = [message.content for message in messages if message.role == 'user']
    if previous and previous[-1].strip() == question.strip():
        previous = previous[:-1]
    continuation = re.fullmatch(r'(?:s[ií][, ]+)?(?:al final )?'
                                r'(?:pas[oó]|ocurri[oó]|sucedi[oó]|eso|lo mismo|tal cual|exacto|s[ií])'
                                r'[.! ]*', question.strip().casefold())
    if continuation and previous and len(question.split()) <= 10:
        return previous[-1][:500]+'\nAhora: '+question[:300]
    return question[:1000]


def contextual_action(question, answer, messages=()):
    import numpy as np
    # Multilingual MiniLM is not a negation/reasoning model. Abstain on denied
    # events instead of reacting to "gané" inside "no gané" as good news.
    if re.search(r'\b(?:no|nunca|jamás|tampoco|mentira|falso)\b', question.casefold()):
        return 'EXPRESSION:neutral', 0., False
    labels, questions, answers = _reference_vectors()
    # Compare the event and Aubar's response separately: concatenating both
    # can let a shared polite phrase outweigh what actually happened.
    event = event_text(question, messages)
    if event != question and re.search(r'\b(?:no|nunca|jamás|tampoco|mentira|falso)\b', event.casefold()):
        return 'EXPRESSION:neutral', 0., False
    vectors = encode_many([event, answer], contextual=True)
    event_weight = .8 if event != question else .55
    similarities = event_weight*(questions@vectors[0]) + (1-event_weight)*(answers@vectors[1])
    scores = {label:float(np.max(similarities[np.array(labels)==label])) for label in set(labels)}
    ranked = sorted(scores, key=lambda label:scores[label], reverse=True)
    label = ranked[0]
    score, margin = scores[label], scores[label]-scores[ranked[1]]
    # Conservative initial gates. Calibrate on held-out conversations before
    # treating this pilot as a general conversation emotion model.
    accepted = score >= .52 and margin >= .045
    return label if accepted else 'EXPRESSION:neutral', score, accepted
