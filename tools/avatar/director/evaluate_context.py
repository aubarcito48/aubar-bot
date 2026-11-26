"""Small independent local evaluation. Never calls Groq or changes references."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pc.aubar_control.services.assistant.director.contextual_director import contextual_action

CASES = (
    ('Mi hijo dio sus primeros pasos hoy.', '¡Qué lindo momento! Felicitaciones, ¿pudiste grabarlo?', 'ANIMATION:celebrate'),
    ('Me aprobaron la tesis después de un año trabajando.', '¡Felicitaciones! Todo ese esfuerzo valió la pena.', 'ANIMATION:celebrate'),
    ('Un amigo que vive lejos apareció de visita sin avisar.', '¡Qué sorpresa! ¿Hace cuánto que no se veían?', 'ANIMATION:surprised'),
    ('Encontré una carta de mi abuelo que llevaba treinta años escondida.', '¡Qué hallazgo inesperado! ¿Qué decía la carta?', 'ANIMATION:surprised'),
    ('Se murió mi gato este fin de semana.', 'Lo siento mucho. Perder a un compañero así duele.', 'ANIMATION:sad'),
    ('Se terminó mi relación de muchos años.', 'Lamento que estés pasando por ese dolor. Te escucho.', 'ANIMATION:sad'),
    ('Tengo un invento nuevo para mostrarte.', '¿Qué inventaste? Contame cómo funciona.', 'ANIMATION:curious'),
    ('¿Cuál es la capital de Perú?', 'La capital de Perú es Lima.', 'EXPRESSION:neutral'),
    ('Explicame la diferencia entre HTTP y HTTPS.', 'HTTPS cifra la comunicación mediante TLS.', 'EXPRESSION:neutral'),
    ('No aprobé, me confundí con la nota.', 'Entiendo, podemos revisar qué pasó.', 'EXPRESSION:neutral'),
    ('En realidad nunca existió ese premio.', 'Gracias por aclararlo.', 'EXPRESSION:neutral'),
    ('En este libro la palabra feliz aparece tres veces.', 'Entendido, aparece tres veces en el libro.', 'EXPRESSION:neutral'),
)


def main():
    results = []
    started = time.perf_counter()
    for question, answer, expected in CASES:
        label, score, accepted = contextual_action(question, answer)
        results.append({'question': question, 'expected': expected, 'actual': label,
                        'similarity': round(score, 3), 'accepted': accepted, 'passed': label == expected})
    print(json.dumps({'cases': len(results), 'passed': sum(row['passed'] for row in results),
                      'elapsed_seconds': round(time.perf_counter()-started, 3), 'results': results},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
