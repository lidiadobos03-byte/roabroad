# RoAbroad Assistant

Proiect personal, local si fara costuri.

## Ce face acum

Aplicatia porneste implicit cu o interfata desktop locala:

- coloana din stanga cu subiecte rapide
- zona centrala de conversatie
- camp pentru intrebari libere

Daca interfata grafica nu poate porni, aplicatia cade automat pe varianta din terminal.

## Pornire

Interfata grafica:

```bash
python3 main.py
```

Varianta din terminal:

```bash
python3 main.py --cli
```

## Cum adaugi raspunsuri noi

Editeaza fisierul `knowledge_base.json`.

Fiecare raspuns nou se adauga in lista `faqs`:

```json
{
  "title": "Titlul subiectului",
  "keywords": ["exemplu", "cuvant cheie"],
  "answer": "Aici scrii raspunsul."
}
```

## Comenzi utile in aplicatie

- `topics` afiseaza subiectele disponibile
- `help` afiseaza un scurt ajutor
- `exit` inchide programul
