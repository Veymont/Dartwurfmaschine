/*
  Dartmaschine – Test mit Referenzfahrt (Homing)        Stand 29.11.2026
  ---------------------------------------------------------------------
  Aufbauend auf Dartmaschine_Test (27.09.2026). Neu:
    - Pan-Richtung umgekehrt (PAN_UMKEHREN = true), damit "minus" zum Endschalter faehrt
    - Referenzfahrt: Befehle  home  /  hp  /  ht
    - Absolute Winkel nach der Referenzfahrt: Befehle  pa  /  ta
    - Software-Grenzen, sobald eine Achse referenziert ist
    - Grenzen gelten auch fuer ps / ts (08.10.2026)
    - Nach jeder Fahrt Meldung: wo die Achse steht und wie weit sie noch kann (08.10.2026)
    - NULLPUNKT = KLICK: 0 Grad ist dort, wo der Endschalter klickt; alle Winkel zaehlen von dort nach oben
    - 11.10.2026 (Steuerung): War die Achse vor der Referenzfahrt schon referenziert, meldet der Sketch
      beim Klick, wie weit sein Zaehler danebenlag ("Pan: Abweichung beim Klick: 3 Schritte (0.68 Grad)").
      So sieht das PC-Programm, ob die Achse Schritte verloren hat (z. B. durch den Rueckstoss).
    - 13.10.2026 (Elektronik): Servo am UBEC (6,2 V), Servohebel mit 25 Zaehnen. Gemessen: HALTEN = 125
      (Bolzen vorne), AUSLOESEN = 150. Servo zieht zum Ausloesen nach OBEN. Unter ca. 90 drueckt der
      Hebel gegen die Wand.
    - 30.11.2026 (Nutzer): Servo neu montiert (Riegelhalter neu gedruckt). Neu gemessen: HALTEN = 35,
      AUSLOESEN = 65 (vorher 125 / 150). Servo zieht weiterhin zum Ausloesen nach OBEN (hoeherer Winkel).
    - 13.10.2026 (Steuerung): Tilt-Referenzfahrt etwas schneller (TILT_REF_SCHNELL 1500 -> 1800), weil die
      Maschine jetzt nach jedem Schuss stromlos wird und vor dem naechsten Schuss neu referenziert.
    - 13.10.2026 (Steuerung): Pan langsamer und sanfter (PAN_MAX_SPEED 400 -> 200, PAN_BESCHL 500 -> 200).
      Mit 100 g Gewicht vorne hat Pan beim Anfahren Schritte verloren (traf weiter links als gemeldet).
    - 13.10.2026 (Steuerung): Die echte Mitte von Pan liegt bei 12.0 Grad (Rohr parallel zur Basis), nicht bei
      5.5 (CAD). Deshalb PAN_START_GRAD 5.5 -> 12.0, PAN_MAX_GRAD 12 -> 18 (die Scheibe braucht ca. +-4.1 Grad),
      PAN_REF_MAXWEG 18 -> 25.
    - 29.11.2026 (Grenzen nach dem Wellenflansch): Grenzen an der Maschine neu gemessen: Pan bleibt 1-18 Grad,
      Tilt geht nach dem Neuzusammenbau nur noch bis ca. 12 Grad -> TILT_MAX_GRAD 27 -> 11. Neu: Bleibt der
      Klick bei der Referenzfahrt aus, faehrt die Achse nicht mehr bis zu 25 Grad weiter. Ist ihre Lage
      bekannt (nach einer frueheren Referenzfahrt, auch nach "off"), sucht sie den Klick nur bis
      PAN_REF_UEBERLAUF / TILT_REF_UEBERLAUF Grad ueber die erwartete Stelle hinaus. Nach dem Einschalten
      (Lage unbekannt) gilt PAN_REF_MAXWEG / TILT_REF_MAXWEG = obere Grenze + 2 Grad.

  Hardware: Arduino UNO R4 Minima + CNC Shield V3 + 2x TMC2209 + 2x NEMA17 (17HS4417)
            2x Endschalter KW11-3Z, Servo DS3218 (Riegel)

  Belegung (CNC Shield V3):
    Pan-Motor   -> Achse X  (STEP D2, DIR D5)   schwarze 4er-Leiste neben Treiber X
    Tilt-Motor  -> Achse Y  (STEP D3, DIR D6)   schwarze 4er-Leiste neben Treiber Y
    Treiber EIN -> D8 (LOW = Motoren bestromt)
    Pan-Endschalter  -> Stiftpaar "X-"  (D9)
    Tilt-Endschalter -> Stiftpaar "Y-"  (D10)
    Servo-Signal     -> Stiftpaar "Abort" (A0)  – Servo-Strom NICHT vom Arduino, sondern vom UBEC (6 V)!

  Bedienung: Serieller Monitor, Zeilenende "New Line"
    home     Referenzfahrt beider Achsen (zuerst Pan, dann Tilt), danach auf die Startposition
    hp       nur Pan referenzieren          ht   nur Tilt referenzieren
    p 2      Pan um +2 Grad (relativ)       p -2  andere Richtung (minus = zum Endschalter)
    t 1      Tilt um +1 Grad (relativ)      t -1  nach unten (minus = zum Endschalter)
    pa 3     Pan auf 3 Grad ab Klick fahren (absolut, erst nach der Referenzfahrt)
    ta 12    Tilt auf 12 Grad ab Klick fahren (absolut, erst nach der Referenzfahrt)
    ps 4     Pan um 4 Mikroschritte (4,44 Schritte = 1 Grad)
    ts 800   Tilt um 800 Mikroschritte (910 Schritte = 1 Grad)
             -> Nach der Referenzfahrt gelten die Grenzen fuer ALLE Fahrbefehle (p, t, pa, ta, ps, ts).
             -> Nach jeder Fahrt meldet das Programm, wo die Achse steht und wie weit sie noch kann.
    s        Status: Endschalter, Positionen, referenziert ja/nein
    h        Riegel HALTEN        r   Riegel AUSLOESEN (danach wieder halten)
    w 35     Servo direkt auf 35 Grad stellen (halten 35, ausloesen 65; seit 30.11.2026)
    on/off   Motoren bestromen / stromlos (nach "off" ist die Referenz verloren)
    x        NOT-STOPP (haelt auch eine laufende Referenzfahrt an)
*/

#include <AccelStepper.h>
#include <Servo.h>

// ---------- Einstellungen, die du anpassen darfst ----------
const int   MIKROSCHRITTE    = 8;      // TMC2209 ohne Jumper = 8
const bool  PAN_UMKEHREN     = true;   // 07.10.: umgekehrt, damit "p -..." zum Pan-Endschalter faehrt
const bool  TILT_UMKEHREN    = false;  // 07.10. geprueft: "t -..." faehrt nach unten zum Tilt-Endschalter
const int   SERVO_HALTEN     = 35;     // Servowinkel: Riegelbolzen drin (30.11.2026, vorher 125)
const int   SERVO_AUSLOESEN  = 65;     // Servowinkel: Riegelbolzen gezogen (30.11.2026, vorher 150)
const float PAN_MAX_SPEED    = 200;    // Mikroschritte pro Sekunde (13.10.2026: vorher 400)
const float PAN_BESCHL       = 200;    // Mikroschritte pro Sekunde^2 (13.10.2026: vorher 500)
const float TILT_MAX_SPEED   = 1400;
const float TILT_BESCHL      = 1400;

// NULLPUNKT = KLICK: Der Winkel, bei dem der Endschalter klickt, ist 0 Grad. Von dort zaehlen alle Winkel nach oben.
const float PAN_SCHALTER_GRAD  = 0.0;
const float TILT_SCHALTER_GRAD = 0.0;

// Startposition: Dorthin faehrt die Achse nach der Referenzfahrt (damit sie nicht auf dem Schalter stehen bleibt).
const float PAN_START_GRAD  = 12.0;  // Mitte: Rohr parallel zur Basis, rechtwinklig zur Scheibe (gemessen 13.10.2026, CAD sagte 5.5)
const float TILT_START_GRAD = 2.2;   // ungefaehr waagrecht (aus dem CAD, an der Maschine nachmessen)

// Software-Grenzen, gemessen ab Klick (gelten erst, wenn die Achse referenziert ist)
const float PAN_MIN_GRAD  = 1.0, PAN_MAX_GRAD  = 18.0;   // 13.10.2026: vorher 12.0 (Mitte liegt bei 12, nicht 5.5)
const float TILT_MIN_GRAD = 0.7, TILT_MAX_GRAD = 11.0;   // 29.11.2026: nach dem Neuzusammenbau nur bis ca. 12, 1 Grad Abstand (vorher 27)

// Referenzfahrt: Geschwindigkeiten in Mikroschritten pro Sekunde, Wege in Grad
const float PAN_REF_SCHNELL  = 20;    // ca. 4,5 Grad pro Sekunde
const float PAN_REF_LANGSAM  = 5;     // ca. 1,1 Grad pro Sekunde
const float TILT_REF_SCHNELL = 1800;  // ca. 2,0 Grad pro Sekunde (13.10.2026: vorher 1500)
const float TILT_REF_LANGSAM = 300;   // ca. 0,3 Grad pro Sekunde
const float PAN_REF_MAXWEG   = 20;    // Lage unbekannt (nach dem Einschalten): nach so vielen Grad ohne Klick Abbruch.
const float TILT_REF_MAXWEG  = 13;    //   = obere Grenze + 2 Grad (29.11.2026, vorher beide 25)
const float PAN_REF_UEBERLAUF  = 2.0; // Lage bekannt: so weit ueber die erwartete Klick-Stelle hinaus, dann Abbruch
const float TILT_REF_UEBERLAUF = 1.0; //   (Pan laesst sich stromlos von Hand drehen, Tilt ist selbsthemmend)
const float PAN_REF_ZURUECK  = 1.0;   // so weit vom Schalter wegfahren, bevor langsam neu angefahren wird
const float TILT_REF_ZURUECK = 0.5;
// ------------------------------------------------------------

// Mechanik (aus dem CAD):
//   Pan: Motor treibt die Plattform direkt -> 200 Vollschritte = 360 Grad
//   Tilt: Spindel M4 (0,7 mm pro Umdrehung), Mutter wandert ca. 0,398 mm pro Grad Tilt
const float PAN_SCHRITTE_PRO_GRAD  = 200.0 * MIKROSCHRITTE / 360.0;
const float TILT_SCHRITTE_PRO_GRAD = (0.398 / 0.7) * 200.0 * MIKROSCHRITTE;

// Pins CNC Shield V3
const int PIN_EN = 8;
const int PIN_ENDSCHALTER_PAN  = 9;
const int PIN_ENDSCHALTER_TILT = 10;
const int PIN_SERVO = A0;

AccelStepper pan(AccelStepper::DRIVER, 2, 5);   // STEP, DIR
AccelStepper tilt(AccelStepper::DRIVER, 3, 6);
Servo riegel;

String zeile = "";
bool panGestoppt = false, tiltGestoppt = false;
bool panReferenziert = false, tiltReferenziert = false;
// Lage bekannt: nach einer erfolgreichen Referenzfahrt. Bleibt auch nach "off" (der Zaehler laeuft weiter),
// wird erst beim Einschalten des Arduino oder nach einer fehlgeschlagenen Referenzfahrt geloescht.
bool panLageBekannt = false, tiltLageBekannt = false;
bool panMelden = false, tiltMelden = false;   // true = nach Ende der Fahrt einmal die Position melden

bool gedrueckt(int pin) { return digitalRead(pin) == LOW; }  // Schalter an COM + NO, gedrueckt = LOW

void motorenEin(bool ein) {
  digitalWrite(PIN_EN, ein ? LOW : HIGH);
  if (!ein) {                      // stromlos = Achsen koennen sich verschieben -> Referenz ungueltig
    panReferenziert = false;
    tiltReferenziert = false;
  }
  Serial.println(ein ? F("Motoren bestromt") : F("Motoren stromlos (von Hand drehbar) - Referenz verloren"));
}

void status() {
  Serial.print(F("Pan-Schalter: "));  Serial.print(gedrueckt(PIN_ENDSCHALTER_PAN) ? F("GEDRUECKT") : F("frei"));
  Serial.print(F("  |  Tilt-Schalter: ")); Serial.println(gedrueckt(PIN_ENDSCHALTER_TILT) ? F("GEDRUECKT") : F("frei"));
  Serial.print(F("Pan: "));  Serial.print(pan.currentPosition() / PAN_SCHRITTE_PRO_GRAD, 2);
  Serial.print(panReferenziert ? F(" Grad (referenziert)") : F(" Grad (NICHT referenziert)"));
  Serial.print(F("  |  Tilt: ")); Serial.print(tilt.currentPosition() / TILT_SCHRITTE_PRO_GRAD, 2);
  Serial.println(tiltReferenziert ? F(" Grad (referenziert)") : F(" Grad (NICHT referenziert)"));
}

void hilfe() {
  Serial.println(F("Befehle: home | hp | ht | p <Grad> | t <Grad> | pa <Grad> | ta <Grad> | ps <Schritte> | ts <Schritte> | s | h | r | w <Winkel> | on | off | x"));
}

// Prueft waehrend einer Referenzfahrt, ob "x" getippt wurde
bool abbruchGewuenscht() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == 'x' || ch == 'X') return true;
  }
  return false;
}

// Faehrt mit fester Geschwindigkeit, bis der Schalter den gewuenschten Zustand hat.
// Rueckgabe: 0 = geschafft, 1 = Weg zu lang (Schalter nicht gefunden), 2 = mit "x" abgebrochen
int fahreBisSchalter(AccelStepper &m, int pin, bool zielGedrueckt, float geschwindigkeit, long maxSchritte) {
  long start = m.currentPosition();
  m.setSpeed(geschwindigkeit);
  while (gedrueckt(pin) != zielGedrueckt) {
    m.runSpeed();
    if (labs(m.currentPosition() - start) > maxSchritte) return 1;
    if (abbruchGewuenscht()) return 2;
  }
  delay(30);   // kurz warten: ein Schalter "prellt" beim Umschalten (flattert ein paar Millisekunden)
  return 0;
}

// Faehrt eine feste Strecke (Schritte, mit Vorzeichen) mit fester Geschwindigkeit
int fahreStrecke(AccelStepper &m, long schritte, float geschwindigkeit) {
  long ziel = m.currentPosition() + schritte;
  m.setSpeed(schritte >= 0 ? fabs(geschwindigkeit) : -fabs(geschwindigkeit));
  while (m.currentPosition() != ziel) {
    m.runSpeed();
    if (abbruchGewuenscht()) return 2;
  }
  return 0;
}

// Referenzfahrt einer Achse. Rueckgabe true = erfolgreich.
bool referenzfahrt(AccelStepper &m, int pin, const __FlashStringHelper *name,
                   float schritteProGrad, float schnell, float langsam,
                   float maxWegGrad, float zurueckGrad, float schalterGrad, float startGrad,
                   float maxSpeed, float beschl, bool warReferenziert,
                   bool lageBekannt, float ueberlaufGrad) {
  long maxSchritte = lround(maxWegGrad * schritteProGrad);
  long zurueck = lround(zurueckGrad * schritteProGrad);
  if (zurueck < 2) zurueck = 2;
  int fehler = 0;

  Serial.print(name); Serial.println(F(": Referenzfahrt startet ..."));

  // 1) Steht die Achse schon auf dem Schalter? Dann zuerst wegfahren (plus), bis er frei ist.
  if (gedrueckt(pin)) {
    fehler = fahreBisSchalter(m, pin, false, schnell, maxSchritte);
    if (!fehler) fehler = fahreStrecke(m, zurueck, schnell);
  }
  // 2) Schnell in Minus-Richtung, bis der Schalter klickt. Ist die Lage bekannt, nur bis knapp ueber die
  //    erwartete Klick-Stelle hinaus (falls der Schalter nicht klickt, faehrt die Achse nicht weiter).
  long maxMinus = maxSchritte;
  if (lageBekannt) {
    long ueberlauf = lround(ueberlaufGrad * schritteProGrad);
    long erwartet = m.currentPosition() - lround(schalterGrad * schritteProGrad) + ueberlauf;
    if (erwartet < ueberlauf) erwartet = ueberlauf;
    if (erwartet < maxMinus) maxMinus = erwartet;
  }
  if (!fehler) fehler = fahreBisSchalter(m, pin, true, -schnell, maxMinus);
  // 3) Ein Stueck zurueck (plus), bis der Schalter sicher frei ist
  if (!fehler) fehler = fahreBisSchalter(m, pin, false, langsam, 4 * zurueck + 10);
  if (!fehler) fehler = fahreStrecke(m, zurueck, langsam);
  // 4) Langsam neu anfahren -> genauer Schaltpunkt
  if (!fehler) fehler = fahreBisSchalter(m, pin, true, -langsam, 6 * zurueck + 10);

  // Bewegung beenden, normale Fahrwerte wiederherstellen
  m.setSpeed(0);
  m.setMaxSpeed(maxSpeed);
  m.setAcceleration(beschl);

  if (fehler == 1) {
    m.setCurrentPosition(m.currentPosition());
    Serial.print(name);
    if (lageBekannt) Serial.println(F(": FEHLER - Schalter nicht gefunden, kein Klick an der erwarteten Stelle. "
                                      "Von Hand verschoben oder Schalter defekt? Pruefen; das naechste home sucht mit vollem Weg."));
    else Serial.println(F(": FEHLER - Schalter nicht gefunden. Kabel, Stiftpaar und Richtung pruefen!"));
    return false;
  }
  if (fehler == 2) {
    m.setCurrentPosition(m.currentPosition());
    Serial.print(name); Serial.println(F(": Referenzfahrt mit x abgebrochen."));
    return false;
  }

  // 5) Hier ist der Schaltpunkt. War die Achse schon referenziert, zuerst melden, wie weit der Zaehler
  //    danebenlag (0 = keine Schritte verloren). Dann Position auf den Schalterwinkel (0 Grad) setzen
  //    und auf die Startposition fahren.
  if (warReferenziert) {
    long abweichung = m.currentPosition() - lround(schalterGrad * schritteProGrad);
    Serial.print(name); Serial.print(F(": Abweichung beim Klick: ")); Serial.print(abweichung);
    Serial.print(F(" Schritte (")); Serial.print(abweichung / schritteProGrad, 2); Serial.println(F(" Grad)"));
  }
  m.setCurrentPosition(lround(schalterGrad * schritteProGrad));
  m.moveTo(lround(startGrad * schritteProGrad));
  Serial.print(name); Serial.print(F(": Klick gefunden = ")); Serial.print(schalterGrad);
  Serial.print(F(" Grad -> fahre auf Startposition ")); Serial.print(startGrad); Serial.println(F(" Grad."));
  return true;
}

void referenzPan() {
  bool vorher = panReferenziert;
  panReferenziert = false;
  panMelden = true;
  panReferenziert = referenzfahrt(pan, PIN_ENDSCHALTER_PAN, F("Pan"), PAN_SCHRITTE_PRO_GRAD,
                                  PAN_REF_SCHNELL, PAN_REF_LANGSAM, PAN_REF_MAXWEG, PAN_REF_ZURUECK,
                                  PAN_SCHALTER_GRAD, PAN_START_GRAD, PAN_MAX_SPEED, PAN_BESCHL, vorher,
                                  panLageBekannt, PAN_REF_UEBERLAUF);
  panLageBekannt = panReferenziert;
}

void referenzTilt() {
  bool vorher = tiltReferenziert;
  tiltReferenziert = false;
  tiltMelden = true;
  tiltReferenziert = referenzfahrt(tilt, PIN_ENDSCHALTER_TILT, F("Tilt"), TILT_SCHRITTE_PRO_GRAD,
                                   TILT_REF_SCHNELL, TILT_REF_LANGSAM, TILT_REF_MAXWEG, TILT_REF_ZURUECK,
                                   TILT_SCHALTER_GRAD, TILT_START_GRAD, TILT_MAX_SPEED, TILT_BESCHL, vorher,
                                   tiltLageBekannt, TILT_REF_UEBERLAUF);
  tiltLageBekannt = tiltReferenziert;
}

// Wartet, bis eine Achse ihre Fahrt beendet hat (z. B. die Fahrt auf die Startposition nach der Referenz)
void warteBisFertig(AccelStepper &m) {
  while (m.distanceToGo() != 0) {
    m.run();
    if (abbruchGewuenscht()) { m.setCurrentPosition(m.currentPosition()); Serial.println(F("NOT-STOPP")); return; }
  }
}

// Grenzen in Mikroschritten: untere aufgerundet, obere abgerundet -> die Grenze wird nie ueberschritten
long minSchritte(float minGrad, float schritteProGrad) { return (long)ceil(minGrad * schritteProGrad); }
long maxSchritte(float maxGrad, float schritteProGrad) { return (long)floor(maxGrad * schritteProGrad); }

// Faehrt eine Achse auf ein Ziel (in Mikroschritten). Ist sie referenziert, wird das Ziel auf die Grenzen beschraenkt.
void fahreAufSchritte(AccelStepper &m, const __FlashStringHelper *name, long ziel, bool referenziert,
                      float minGrad, float maxGrad, float schritteProGrad) {
  if (referenziert) {
    long lo = minSchritte(minGrad, schritteProGrad);
    long hi = maxSchritte(maxGrad, schritteProGrad);
    if (ziel < lo) { ziel = lo; Serial.print(name); Serial.println(F(": GRENZE - faehrt nur bis zur unteren Grenze")); }
    if (ziel > hi) { ziel = hi; Serial.print(name); Serial.println(F(": GRENZE - faehrt nur bis zur oberen Grenze")); }
  } else {
    Serial.print(name); Serial.println(F(": ACHTUNG nicht referenziert -> keine Grenzen! (zuerst home)"));
  }
  m.moveTo(ziel);
}

// Winkel-Befehle (p, t, pa, ta): Grad in Schritte umrechnen, dann wie oben
void fahreAufGrad(AccelStepper &m, const __FlashStringHelper *name, float grad, bool referenziert,
                  float minGrad, float maxGrad, float schritteProGrad) {
  fahreAufSchritte(m, name, lround(grad * schritteProGrad), referenziert, minGrad, maxGrad, schritteProGrad);
}

// Schritt-Befehle (ps, ts): um so viele Schritte weiter, dann wie oben
void fahreSchritte(AccelStepper &m, const __FlashStringHelper *name, long schritte, bool referenziert,
                   float minGrad, float maxGrad, float schritteProGrad) {
  fahreAufSchritte(m, name, m.currentPosition() + schritte, referenziert, minGrad, maxGrad, schritteProGrad);
}

// Meldung nach einer Fahrt: wo steht die Achse und wie weit kann sie noch (in Grad und in Mikroschritten)
void meldePosition(AccelStepper &m, const __FlashStringHelper *name, bool referenziert,
                   float minGrad, float maxGrad, float schritteProGrad) {
  long pos = m.currentPosition();
  Serial.print(name); Serial.print(F(": steht bei ")); Serial.print(pos / schritteProGrad, 2);
  Serial.print(F(" Grad (")); Serial.print(pos); Serial.print(F(" Schritte)"));
  if (referenziert) {
    long runter = pos - minSchritte(minGrad, schritteProGrad);
    long hoch   = maxSchritte(maxGrad, schritteProGrad) - pos;
    Serial.print(F("  |  noch moeglich: minus ")); Serial.print(runter / schritteProGrad, 2);
    Serial.print(F(" Grad (")); Serial.print(runter); Serial.print(F(" Schritte), plus "));
    Serial.print(hoch / schritteProGrad, 2);
    Serial.print(F(" Grad (")); Serial.print(hoch); Serial.println(F(" Schritte)"));
  } else {
    Serial.println(F("  |  nicht referenziert -> Grenzen unbekannt"));
  }
}

void befehl(String c) {
  c.trim();
  if (c.length() == 0) return;
  int leer = c.indexOf(' ');
  String cmd = (leer < 0) ? c : c.substring(0, leer);
  float wert = (leer < 0) ? 0 : c.substring(leer + 1).toFloat();
  float panJetzt  = pan.currentPosition()  / PAN_SCHRITTE_PRO_GRAD;
  float tiltJetzt = tilt.currentPosition() / TILT_SCHRITTE_PRO_GRAD;

  if (cmd == "home")    { referenzPan(); if (panReferenziert) { warteBisFertig(pan); referenzTilt(); } }
  else if (cmd == "hp") { referenzPan(); }
  else if (cmd == "ht") { referenzTilt(); }
  else if (cmd == "p")  { fahreAufGrad(pan,  F("Pan"),  panJetzt + wert,  panReferenziert,  PAN_MIN_GRAD,  PAN_MAX_GRAD,  PAN_SCHRITTE_PRO_GRAD); panMelden = true; }
  else if (cmd == "t")  { fahreAufGrad(tilt, F("Tilt"), tiltJetzt + wert, tiltReferenziert, TILT_MIN_GRAD, TILT_MAX_GRAD, TILT_SCHRITTE_PRO_GRAD); tiltMelden = true; }
  else if (cmd == "pa") { if (panReferenziert)  { fahreAufGrad(pan,  F("Pan"),  wert, true, PAN_MIN_GRAD,  PAN_MAX_GRAD,  PAN_SCHRITTE_PRO_GRAD);  panMelden = true; }
                          else Serial.println(F("Pan ist nicht referenziert -> zuerst hp oder home")); }
  else if (cmd == "ta") { if (tiltReferenziert) { fahreAufGrad(tilt, F("Tilt"), wert, true, TILT_MIN_GRAD, TILT_MAX_GRAD, TILT_SCHRITTE_PRO_GRAD); tiltMelden = true; }
                          else Serial.println(F("Tilt ist nicht referenziert -> zuerst ht oder home")); }
  else if (cmd == "ps") { fahreSchritte(pan,  F("Pan"),  lround(wert), panReferenziert,  PAN_MIN_GRAD,  PAN_MAX_GRAD,  PAN_SCHRITTE_PRO_GRAD); panMelden = true; }
  else if (cmd == "ts") { fahreSchritte(tilt, F("Tilt"), lround(wert), tiltReferenziert, TILT_MIN_GRAD, TILT_MAX_GRAD, TILT_SCHRITTE_PRO_GRAD); tiltMelden = true; }
  else if (cmd == "s")  { status(); }
  else if (cmd == "h")  { riegel.write(SERVO_HALTEN); Serial.println(F("Riegel HALTEN")); }
  else if (cmd == "r")  { riegel.write(SERVO_AUSLOESEN); Serial.println(F("Riegel AUSLOESEN")); delay(400); riegel.write(SERVO_HALTEN); Serial.println(F("Riegel wieder HALTEN")); }
  else if (cmd == "w")  { int w = constrain((int)wert, 0, 180); riegel.write(w); Serial.print(F("Servo auf ")); Serial.println(w); }
  else if (cmd == "on") { motorenEin(true); }
  else if (cmd == "off"){ motorenEin(false); }
  else if (cmd == "x")  { pan.stop(); tilt.stop(); pan.setCurrentPosition(pan.currentPosition()); tilt.setCurrentPosition(tilt.currentPosition()); Serial.println(F("NOT-STOPP")); }
  else { Serial.print(F("Unbekannt: ")); Serial.println(c); hilfe(); }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_EN, OUTPUT);
  pinMode(PIN_ENDSCHALTER_PAN, INPUT_PULLUP);
  pinMode(PIN_ENDSCHALTER_TILT, INPUT_PULLUP);

  pan.setPinsInverted(PAN_UMKEHREN, false, false);
  tilt.setPinsInverted(TILT_UMKEHREN, false, false);
  pan.setMaxSpeed(PAN_MAX_SPEED);   pan.setAcceleration(PAN_BESCHL);
  tilt.setMaxSpeed(TILT_MAX_SPEED); tilt.setAcceleration(TILT_BESCHL);

  riegel.attach(PIN_SERVO);
  riegel.write(SERVO_HALTEN);

  delay(1500);
  Serial.println(F("=== Dartmaschine Test mit Referenzfahrt ==="));
  motorenEin(true);
  hilfe();
  status();
}

void loop() {
  // Befehle lesen
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { befehl(zeile); zeile = ""; }
    else zeile += ch;
  }

  // Sicherheit: Faehrt eine Achse in NEGATIVER Richtung auf ihren Endschalter, wird sie angehalten.
  if (gedrueckt(PIN_ENDSCHALTER_PAN) && pan.distanceToGo() < 0) {
    pan.setCurrentPosition(pan.currentPosition());
    if (!panGestoppt) { Serial.println(F("Pan-Endschalter erreicht -> gestoppt")); panGestoppt = true; }
  } else panGestoppt = false;
  if (gedrueckt(PIN_ENDSCHALTER_TILT) && tilt.distanceToGo() < 0) {
    tilt.setCurrentPosition(tilt.currentPosition());
    if (!tiltGestoppt) { Serial.println(F("Tilt-Endschalter erreicht -> gestoppt")); tiltGestoppt = true; }
  } else tiltGestoppt = false;

  pan.run();
  tilt.run();

  // Fahrt fertig? -> einmal melden, wo die Achse steht und wie weit sie noch kann
  if (panMelden && pan.distanceToGo() == 0) {
    panMelden = false;
    meldePosition(pan, F("Pan"), panReferenziert, PAN_MIN_GRAD, PAN_MAX_GRAD, PAN_SCHRITTE_PRO_GRAD);
  }
  if (tiltMelden && tilt.distanceToGo() == 0) {
    tiltMelden = false;
    meldePosition(tilt, F("Tilt"), tiltReferenziert, TILT_MIN_GRAD, TILT_MAX_GRAD, TILT_SCHRITTE_PRO_GRAD);
  }
}
