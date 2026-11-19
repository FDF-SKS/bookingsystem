# Nyt bookingsystem til kurserne i FDF
Dette er et forsøg på at lave et nyt booking system til kurserne indenfor FDF. Det er work-in-progress, så bær over med os!


## Framework
Web appen er bygget som en Django web app. Det er et framework hvor du som udvikler primært arbejder i python, og bruger python scripts server side til at håndtere databasen og servere html. Det gør at det programmeringssprog du skal sætte dig ind i primært er python, hvilket er meget udbredt inden for en række grene af programmering, og ikke blot web-udvikling. Dette skulle gøre "bar of entry" lavere for flere.

Vil du læse mere om Django?:
https://docs.djangoproject.com/en/5.2/


Skal du bare have installeret Django og komme igang?:
https://docs.djangoproject.com/en/5.2/intro/install/


## 🧩 Miljøvariabler (.env-filer)

Projektet bruger tre forskellige opsætninger, og de styres af variablen `ENVIRONMENT`:

| `ENVIRONMENT` | Database | Email | Redis | Webserver | Bruges til |
|---------------|----------|-------|-------|-----------|------------|
| `dev`         | SQLite (`src/db.sqlite3`) | printes i terminalen | ikke nødvendig (Celery kører inline) | `runserver` | Lokal udvikling på din egen maskine |
| `staging`     | Postgres i container | Amazon SES | påkrævet | gunicorn | Test af Docker-opsætning / staging-server |
| `production`  | Postgres i container | Amazon SES | påkrævet | gunicorn | Den rigtige server |

Der findes to skabeloner i repoet. Begge indeholder **kun dummy-værdier** og må gerne ligge offentligt på GitHub:

| Fil | Kopiér til | Indhold |
|-----|------------|---------|
| `.env.example` | `.env` | Lokal udvikling (`ENVIRONMENT=dev`) |
| `.env.staging.example` | `.env.staging` | Docker-staging (`ENVIRONMENT=staging`) |

> ⚠️ `.env` og `.env.staging` er listet i `.gitignore`. De må aldrig committes, og de må ikke genbruge produktionens nøgler eller database-adgangskode.

Skal du bruge en anden værdi end dummy-værdierne, f.eks. en rigtig `DJANGO_SECRET_KEY`, kan du generere en med (samme kommando på alle platforme):
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```


## Opsætning (lokal udvikling)
> OBS! Det antages at du allerede har Python samt Git kørende på din maskine.

### 1. Klon repository
```bash
git clone https://github.com/FDF-SKS/bookingsystem
cd bookingsystem
```

### 2. Opret virtual environment
Django kører på Python, så for at sikre at vi har de rigtige pakker installeret, laver vi et virtual environment. Her er kommandoerne **ikke** ens på de tre platforme.

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**Windows (cmd / Kommandoprompt):**
```bat
python -m venv venv
venv\Scripts\activate.bat
```

> Får du i PowerShell fejlen *"running scripts is disabled on this system"*, kør da én gang:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

Når det virker, står der `(venv)` foran din prompt. Så skal alle `python`- og `pip`-kommandoer herunder køres i det aktiverede environment.

### 3. Installer afhængigheder
Køres fra repository-roden – samme kommando på alle platforme:
```bash
pip install -r src/requirements.txt
```

### 4. Opret din `.env`-fil
Selve kommandoen til at kopiere filen er forskellig fra Windows til macOS/Linux.

**macOS / Linux:**
```bash
cp .env.example .env
nano .env          # eller brug din foretrukne editor
```

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
notepad .env       # eller åbn i VS Code med: code .env
```

**Windows (cmd / Kommandoprompt):**
```bat
copy .env.example .env
notepad .env
```

Filen skal have `ENVIRONMENT=dev`, når du kører Django direkte på din maskine. Så bruges SQLite, emails printes i terminalen, og du behøver hverken Postgres eller Redis.

### 5. Kør database-migreringer
Gå ind i `src`-mappen og kør migreringerne – samme kommando på alle platforme:
```bash
cd src
python manage.py migrate
```

Hvis det er første gang der migreres, skal du oprette en superbruger for at få adgang til Django admin. Email og password kan bagefter bruges til at logge ind på booking-siden:
```bash
python manage.py createsuperuser
```

### 6. Start udviklingsserveren
Samme kommando på alle platforme (husk at du stadig står i `src`-mappen):
```bash
python manage.py runserver
```

Du skulle gerne få en meddelelse i terminalen der ligner den her:
```bash
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).
Django version 5.2.10, using settings 'core.settings'
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-C.
```

Nu skulle siden gerne være oppe på `http://127.0.0.1:8000`, og du kan logge ind med din superbruger. Den er desværre helt tom, så nu kan du gå igang med at fylde den med dummy data.

> 🔑 Login foregår med **email** – ikke brugernavn. Passkeys og engangskoder via email er også understøttet, og kan sættes op under kontoindstillingerne.

### 7. Fyld systemet med demo-data
Når databasen er tom, kan du oprette et demo-event med hold, brugere, varer og bookinger til alle bookingtyper med én kommando (kør fra `src`-mappen):
```bash
python manage.py generate_dummy_data
```
Kommandoen opretter bl.a.:
- et aktivt event (`[demo] Event`) med deadlines i fremtiden – andre events sættes til inaktive
- hold og brugere (`demo1`, `demo2`, ...). Antallet følger `--per-model`
- tjanser, slutrengøringsopgaver og tildelinger
- varer og bookinger pr. bookingmodel (Butikken, AktivitetsTeam, Løb, SOS, Foto, Sjak, Teknik og Depot)

Alle rækker er markeret med `[demo]`, så de er nemme at kende og fjerne igen. Kommandoen kan køres flere gange uden at lave dubletter. Administratorer uden et hold bliver tilknyttet det første demo-hold, så teamafgrænsede sider også viser data.

| Kommando | Betydning |
|---|---|
| `python manage.py generate_dummy_data` | Opret det der mangler (5 pr. model) |
| `python manage.py generate_dummy_data --per-model 3` | Vælg antal varer/bookinger pr. model |
| `python manage.py generate_dummy_data --reset` | Slet alt demo-data og opret det forfra |

> 🔐 Ved lokal kørsel (`DEBUG=True`) kan du logge ind som `demo1@example.com` med adgangskoden `demo12345`.

> ⚠️ Kommandoen nægter at køre i produktion (`ENVIRONMENT=production`), medmindre du tilføjer `--force`.

**Tilføj en ny bookingtype:** Læg en `demo.py` i appen med en `DemoFactory`-subklasse og `FACTORY = DinFactory`. Kommandoen finder selv modulet, så du skal ikke ændre kommandoen. Se `src/Butikken/demo.py` som skabelon, og `src/utils/demo.py` for de hjælpefunktioner, alle factories deler.


## ✅ Tests
Kør fra `src`-mappen – samme kommando på alle platforme:
```bash
python manage.py test
```

GitHub Actions-workflowet **Django Tests** (`.github/workflows/django.yml`) kører automatisk `manage.py check`, `makemigrations --check` og hele testsuiten ved hvert push og hver pull request. En PR kan ikke merges hvis testene fejler.


## 📚 Wiki-guides
Wikien har et sæt indbyggede guides til bookingsystemet. De ligger som HTML-filer i `src/Wiki/guides/pages/` og oprettes i databasen med:
```bash
python manage.py seed_wiki_guides
```
Kommandoen er idempotent: findes en side allerede, røres den ikke. Brug `--update` for at overskrive titel, indhold og placering med det, der står i filerne, og `--dry-run` for at se ændringerne først. Billederne ligger i `src/static/wiki/guides/` og bliver en del af `collectstatic`.

Ved deploy til produktion kører `scripts/server/booking-deploy` kommandoen med `--update`, så guiderne altid følger koden. Sider, der oprettes i wiki-editoren og ikke indgår i guidelisten, bliver ikke rørt.

Retter man en side direkte i wiki-editoren, skal man også rette HTML-filen – ellers bliver ændringen overskrevet næste gang, nogen kører `--update`.


## 🔔 PWA, push-notifikationer og kalenderabonnement
Appen kan installeres som PWA på iOS og Android. Når den er installeret, kan brugeren få systemnotifikationer og abonnere på sine opgaver og sit rammeprogram i telefonens kalenderapp. Indstillingerne findes under **Min profil → Notifikationer & kalender** (eller `/notifications/settings/`).

### Push-notifikationer
Følgende hændelser kan give en push-notifikation:
- en booking bliver **godkendt** eller **afvist** (Sjak, Teknik, Foto, SOS, AktivitetsTeam, Depot og Butikken)
- der tildeles en **ny tjanse** eller **slutrengøringsoppgave** til brugerens team
- en **programblok** starter inden for `NOTIFICATIONS_UPCOMING_MINUTES` (standard 30 min.)
- en **tjanse med frist i dag** varsles fra `NOTIFICATIONS_TASK_REMINDER_HOUR` (standard kl. 8)

Push kræver et VAPID-nøglepar. Generér det én gang pr. miljø:
```bash
python manage.py generate_vapid_keys
```
Sæt derefter værdierne i `.env`:
```
WEBPUSH_VAPID_PUBLIC_KEY=...
WEBPUSH_VAPID_PRIVATE_KEY=...
WEBPUSH_VAPID_SUBJECT=mailto:din@adresse.dk
```
Uden nøglerne viser indstillingssiden en advarsel, og der sendes ingen push – resten af appen virker som normalt.

> ⚠️ Push virker kun over **HTTPS** (localhost er undtaget i de fleste browsere). På iPhone/iPad skal appen være føjet til hjemmeskærmen (iOS 16.4+), før notifikationer kan slås til.

Påmindelser planlægges af **Celery beat**. Kør både worker og beat:
```bash
celery -A core worker -l info
celery -A core beat -l info
```
i `src`-mappen (kræver Redis). Docker-opsætningerne har allerede en `beat`-service ved siden af `worker`.

### Offline
Service workeren gemmer app-skallet (CSS, JS, ikoner og CDN-filer) samt de sider, brugeren har åbnet. Siderne gemmes **pr. bruger**, og når appen er offline viser en bjælke nederst, hvornår dataen sidst blev hentet. Log ud rydder brugerens gemte sider. Sider under `/admin/`, `/accounts/` og kalenderfeeds gemmes ikke.

### Kalenderabonnement
Hver bruger har et personligt, token-beskyttet iCalendar-feed:
```
/notifications/calendar/<token>.ics            # opgaver + rammeprogram
/notifications/calendar/<token>.ics?feed=tasks # kun opgaver
/notifications/calendar/<token>.ics?feed=program # kun rammeprogram
```
Siden viser både `https://`- og `webcal://`-links. Feeden indeholder brugerens egne teamblokke, det fælles rammeprogram for aktive events samt teamets tjanser med frist. Kalenderappen henter ændringer automatisk (ca. hvert 15.–60. minut, afhængigt af appen). Linket kan fornys på indstillingssiden, hvis det er blevet delt ved en fejl.

Vil man tilføje endnu en bookingmodel til push, skal den registreres i `src/notifications/bookings.py`.


## 🚀 Sådan kører du projektet

### 1. Lokal Udvikling
Bedst til hurtige UI/UX ændringer og test af logik. Følg opsætningen ovenfor (punkt 1-6) – den ender med, at serveren kører.

Applikationen er nu tilgængelig på `http://localhost:8000`.

---

### 2. Staging (Docker)
At teste på din maskine er fint nok. Vi bruger Docker til at teste hvordan det virker på noget der er sat op som produktionsserveren, og som minder mere om den.
> OBS: For at komme videre skal du have Docker Desktop installeret og kørende. [Kom igang med Docker](https://www.docker.com/get-started/)

Staging bruger en **separat** env-fil, så den ikke overskriver din lokale `.env`. Kopiér skabelonen (kommandoen er forskellig på Windows og macOS/Linux):

**macOS / Linux:**
```bash
cp .env.staging.example .env.staging
chmod 600 .env.staging
```

**Windows (PowerShell eller cmd):**
```powershell
Copy-Item .env.staging.example .env.staging
```

Herefter er resten ens på alle platforme:
```bash
docker compose -f docker-compose.staging.yaml --env-file .env.staging up -d --build
```

Første gang du starter miljøet, skal du oprette en superbruger i containeren:
```bash
docker compose -f docker-compose.staging.yaml --env-file .env.staging exec web python manage.py createsuperuser
```

Staging-miljøet er tilgængeligt på `http://localhost:8001`. Email-nøglerne i `.env.staging.example` er bevidst ugyldige, så staging ikke kan sende rigtige emails.

> 🧯 **Fejlfinding:** Får du `Database is uninitialized and superuser password is not specified`, mangler der en database-adgangskode i `.env.staging`. Postgres læser `POSTGRES_PASSWORD`/`POSTGRES_USER`/`POSTGRES_DB`, og de sættes i `docker-compose.staging.yaml` ud fra `DATABASE_PASSWORD`/`DATABASE_USERNAME`/`DATABASE_NAME`. Kontrollér at `DATABASE_PASSWORD` er udfyldt, og start igen. Er containeren allerede startet halvt op, kan du rydde staging-volumet (sletter kun staging-data) med:
> ```bash
> docker compose -f docker-compose.staging.yaml --env-file .env.staging down -v
> ```

> 🧯 **Fejlfinding (403 ved login):** Et `POST` til `/accounts/login/` med status 403 betyder, at CSRF-kontrollen fejlede – ikke at passwordet er forkert. Årsagen skrives kun til serverloggen (brugeren ser fortsat Djangos standard-403-side):
> ```bash
> docker compose -f docker-compose.staging.yaml --env-file .env.staging logs web | grep CSRF
> ```
> De typiske årsager er:
> - Du åbner siden på én adresse og logger ind på en anden (`localhost` og `127.0.0.1` deler ikke cookies). Brug samme adresse hele vejen.
> - Siden blev indlæst før containeren blev genstartet – genindlæs login-siden og prøv igen.
> - Adressen mangler i `CSRF_TRUSTED_ORIGINS` i `.env.staging` (skabelonen har både staging-domænet og `http://localhost:8001`).
> - nginx skal sende `proxy_set_header Host $http_host` (ikke `$host`). Med `$host` mister Django porten, og så afvises samme-origin POSTs på ikke-standard-porte som `localhost:8001`.

> 🧯 **Fejlfinding (Windows):** Fejler `web` med `exec /app/entrypoint.sh: no such file or directory`, skyldes det næsten altid CRLF-linieskift i en Windows-checkout – shebang'en bliver `#!/bin/bash\r`. Repoet har en `.gitattributes`, der tvinger LF, og `dockerfile` fjerner desuden eventuelle `\r` ved build. Kør derfor en **rebuild** af imaget:
> ```bash
> docker compose -f docker-compose.staging.yaml --env-file .env.staging build --no-cache web
> docker compose -f docker-compose.staging.yaml --env-file .env.staging up -d
> ```

---

## 🚢 Deployment til Produktion (Hetzner)

### Trin A: Byg og push Docker-imaget fra din lokale maskine
Imaget skal bygges til serverens arkitektur. Serveren er en Hetzner ARM-maskine (`linux/arm64`). På en Apple Silicon-mac (M1/M2/M3) er `linux/arm64` default; på en Intel-mac skal `--platform linux/arm64` angives eksplicit. Kommandoen er:
```bash
docker login -u mglavind
docker buildx build --platform linux/arm64 -f dockerfile -t mglavind/booking-app:latest --push .
```

Vil du bygge ét image, der virker på både ARM og Intel, kan du bruge multi-arch (kræver buildx med emulation til amd64):
```bash
docker buildx build --platform linux/amd64,linux/arm64 -f dockerfile -t mglavind/booking-app:latest --push .
```

Har du ikke Docker Hub-adgang, kan du i stedet bygge lokalt uden `--push` og få imaget overført på anden vis.

### Trin B: Udrulning på serveren
CI får **ingen shell** på serveren. `.github/workflows/hetzner.yml` logger ind som brugeren `deploy`, hvis SSH-nøgle er låst til én kommando (`forced command`). Den starter systemd-unit'en `booking-deploy.service`, som kører det root-ejede script `/usr/local/sbin/booking-deploy`:

1. `docker compose pull web` – henter det nyeste image fra Docker Hub
2. `docker compose up -d` – genstarter containere
3. `python manage.py migrate --noinput` – opdaterer databaseskemaet
4. `python manage.py collectstatic --noinput` – indsamler statiske filer (essentielt for **Unfold** admin-temaet)
5. `python manage.py seed_wiki_guides --update` – opdaterer wiki-guiderne fra `src/Wiki/guides`
6. `docker image prune -f` – rydder op i gamle images

Scriptet ligger fast på serveren (root-ejet, `0755`), så en ændring i workflowet kan ikke ændre *hvad* der køres med root-rettigheder – kun *hvornår* det udløses. Loggen vises i Actions-runnet og i `journalctl -u booking-deploy`.

> ⚠️ Retter du `scripts/server/booking-deploy`, skal filen kopieres til serveren igen (se engangsopsætningen nedenfor), før ændringen virker.

#### Engangsopsætning på serveren
```bash
# 1) Fra din egen maskine: kopiér opsætningsfilerne op på serveren
scp scripts/server/booking-deploy scripts/server/booking-deploy-ssh \
    scripts/server/setup-deploy-user.sh root@<server-ip>:/tmp/
```
```bash
# 2) På serveren, som root – med din nye deploy-nøgles .pub-fil
ssh root@<server-ip>
bash /tmp/setup-deploy-user.sh /sti/til/deploy_key.pub
```

Scriptet opretter:
- brugeren `deploy` – uden shell og **uden** docker-gruppe (docker-adgang er reelt root-adgang)
- `/usr/local/sbin/booking-deploy` og `booking-deploy-ssh` (root-ejede)
- systemd-unit'en `booking-deploy.service`
- sudo-regel for **kun** `booking-deploy-ssh`
- `~deploy/.ssh/authorized_keys` med `restrict,command="..."`

Repository-secrets bagefter:

| Secret | Indhold |
|--------|---------|
| `HETZNER_HOST` | serverens hostname/IP |
| `HETZNER_SSH_KEY` | den **private** deploy-nøgle (ikke root-nøglen) |
| `HETZNER_HOST_FINGERPRINT` | `SHA256:...` for serverens host key |

#### Rotér deploy-nøglen
1. `ssh-keygen -t ed25519 -C "gh-actions-deploy" -f deploy_key -N ""`
2. Kør `setup-deploy-user.sh /sti/deploy_key.pub` igen på serveren (idempotent).
3. Opdatér `HETZNER_SSH_KEY` i GitHub.
4. Kør **Deploy to Hetzner** manuelt og bekræft at det virker.
5. Slet den gamle nøgle fra `/root/.ssh/authorized_keys` og fra GitHub.

#### Hærdning af repoet
- **Environment approvals:** jobbet bruger `environment: production`. Tilføj *required reviewers* under Settings → Environments, så et deploy kræver godkendelse.
- **Branch protection** på `main`: kræv PR-review, og brug gerne `CODEOWNERS` på `.github/workflows/`, så workflow-ændringer ikke kan merges uden review.
- **Vær opmærksom på den reelle tillid:** selv med denne opsætning er den største risiko stadig, at en angriber kan pushe et ondsindet image til Docker Hub eller ændre CI. Det image kører ved næste deploy. Derfor: beskyttede environments, branch protection og rotation af `DOCKERHUB_TOKEN`.

Vil du deploye manuelt som root (fx ved fejlfinding), kan du stadig:
```bash
ssh root@<server-ip>
/usr/local/sbin/booking-deploy
```

> 🔐 Huskeseddel: produktionens `.env` ligger **kun** på serveren. Den er ikke i repoet og må ikke kopieres til din lokale maskine eller til staging.

---

## 🛠️ Almindelige Vedligeholdelseskommandoer

### Logs & Fejlfinding
Alle kommandoer er ens på alle platforme.

**Følg live logs:**
```bash
docker compose logs -f web
```

**Åbn Django shell:**
```bash
docker compose exec web python manage.py shell
```

**Genstart services:**
```bash
docker compose restart
```

---

### Database Backup
Selve kommandoen er ens – kun datoformatet i filnavnet er forskelligt.

**macOS / Linux:**
```bash
docker compose exec -T db sh -c 'pg_dump -U "$DATABASE_USERNAME" "$DATABASE_NAME"' > db_backup_$(date +%F).sql
```

**Windows (PowerShell):**
```powershell
docker compose exec -T db sh -c 'pg_dump -U "$DATABASE_USERNAME" "$DATABASE_NAME"' > db_backup_$(Get-Date -Format yyyy-MM-dd).sql
```

Dette opretter en backup-fil med dagens dato i filnavnet (f.eks. `db_backup_2026-02-12.sql`).

---

### Email (Amazon SES)

Emails sendes via Celery (`worker`-servicen) og Amazon SES (`django-ses`). Status følges under Admin > Emails.

**Miljøvariabler (`.env.staging.example` viser formatet):**
```
SITE_URL=https://booking.markusglavind.dk
DEFAULT_FROM_EMAIL=<verificeret afsender i SES>
AWS_SES_REGION_NAME=eu-north-1
AWS_SES_ACCESS_KEY_ID=...
AWS_SES_SECRET_ACCESS_KEY=...
AWS_SES_CONFIGURATION_SET=<navn på configuration set>
```

**AWS-opsætning:**
1. Verificér domænet i SES (DKIM, SPF, DMARC) og ansøg om production access.
2. Opret et SNS-topic og en configuration set med event destination (Delivery, Bounce, Complaint) til topicet.
3. Tilføj en HTTPS-subscription på `https://<domæne>/ses/notifications/` (bekræftes automatisk af Django).
4. IAM-bruger med kun `ses:SendRawEmail` (og `ses:SendEmail`) til afsender-identiteten.

**Test på staging:** send til `success@`, `bounce@` og `complaint@simulator.amazonses.com` og kontrollér status i Email-log.

**Oprydning af email-log:** bodies slettes straks efter afsendelse. Kør dagligt via cron for at rydde fejlede emails (>7 dage) og slette log-rækker (>90 dage):
```bash
30 3 * * * docker compose exec -T web python manage.py cleanup_email_logs
```
