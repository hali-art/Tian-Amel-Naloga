# Načrt podatkovne baze in ER-diagram

Naloga #3: entitete Uporabnik, Frizer, Storitev, Termin, Rezervacija.

## ER-diagram

```mermaid
erDiagram
    UPORABNIK ||--o{ REZERVACIJA : "naredi"
    UPORABNIK |o--o| FRIZER : "je lahko račun frizerja"
    FRIZER ||--o{ REZERVACIJA : "izvaja"
    STORITEV ||--o{ REZERVACIJA : "se rezervira"

    UPORABNIK {
        int id PK
        string username UK
        string first_name
        string last_name
        string email
        string password
    }
    FRIZER {
        int id PK
        string ime
        int uporabnik_id FK "neobvezno, unikatno"
        time zacetek_dela
        time konec_dela
    }
    STORITEV {
        int id PK
        string ime UK
        text opis
        decimal cena
        int trajanje "minute"
    }
    REZERVACIJA {
        int id PK
        int uporabnik_id FK
        int frizer_id FK
        int storitev_id FK
        date datum "termin"
        time ura "termin"
        string status "potrjena / preklicana"
        datetime ustvarjeno
    }
```

## Opis entitet

| Entiteta | Tabela v Djangu | Opomba |
|---|---|---|
| Uporabnik | `auth_user` (vgrajeni `User`) | Registracija in prijava uporabljata Djangov `User`, zato svoje tabele ne dodajamo. |
| Frizer | `rezervacije_frizer` | Ima delovni čas. Z neobveznim `uporabnik` se frizer poveže z računom in vidi svoj pregled. |
| Storitev | `rezervacije_storitev` | Ime, opis, cena v € in trajanje v minutah. |
| Termin | del `rezervacije_rezervacija` (`datum` + `ura`) | Termin je navidezna entiteta: prosti termini niso shranjeni, računa jih `prosti_termini()` v `views.py` iz delovnega časa frizerja, trajanja storitve in potrjenih rezervacij. |
| Rezervacija | `rezervacije_rezervacija` | Povezuje uporabnika, frizerja in storitev ter določa termin. Status je `potrjena` ali `preklicana`. |

## Relacije

- Uporabnik 1 : N Rezervacija (`on_delete=CASCADE`)
- Frizer 1 : N Rezervacija (`on_delete=PROTECT`, frizerja z rezervacijami ni mogoče izbrisati)
- Storitev 1 : N Rezervacija (`on_delete=PROTECT`)
- Uporabnik 1 : 0..1 Frizer (`OneToOne`, `on_delete=SET_NULL`)

## Omejitve

- `UniqueConstraint(frizer, datum, ura)` za potrjene rezervacije: isti frizer ne more imeti dveh potrjenih rezervacij ob isti uri, preklicane pa ne štejejo.
- `Frizer.zacetek_dela < konec_dela` (preveri `clean()`).
- `Storitev.ime` je unikatno, cena je najmanj 0, trajanje najmanj 5 minut.
- Indeks na `(frizer, datum)` pospeši iskanje prostih terminov.
