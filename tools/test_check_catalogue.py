"""python3 -m unittest discover tools"""
import unittest

from check_catalogue import check

F = "[.badge.foundation]#Foundation#"
SOL = ".Lösung\n[%collapsible]\n====\nAntwort\n====\n"


def doc(pre="", jg3="", outside="", tail="[#jahrgang-4]\n== 4\n[#jahrgang-5]\n== 5\n"):
    return (f"= Titel\n\n[#voraussetzungen]\n== V\n\n{pre}\n[#jahrgang-3]\n== 3\n\n{jg3}\n"
            f"{tail}[#ausserhalb-von-syp]\n== A\n\n{outside}")


def question(qid="q1", badges=F, solution=SOL, topic="[#t]\n=== T\n\n", title="Frage"):
    anchor = f"[#{qid}]\n" if qid else ""
    return f"{topic}{anchor}==== {title} {badges}\n\n* Was?\n\n{solution}\n"


class CheckTest(unittest.TestCase):
    def errors(self, text, anchors=()):
        return check(text, anchors)[0]

    def assertError(self, text, part, anchors=()):
        errors = self.errors(text, anchors)
        self.assertTrue(any(part in e for e in errors), errors)

    def test_valid(self):
        errors, missing, counts = check(doc(pre=question(), jg3=question("q2", topic="[#u]\n=== U\n")), ["q1", "t"])
        self.assertEqual(([], []), (errors, missing))
        self.assertEqual((1, 1), (counts["voraussetzungen"], counts["jahrgang-3"]))

    def test_id_missing(self):
        self.assertError(doc(jg3=question(qid=None)), "Kennung [#...] fehlt")

    def test_id_twice(self):
        self.assertError(doc(jg3=question() + question(topic="")), "Kennung q1 kommt mehrfach vor")

    def test_level_missing(self):
        self.assertError(doc(jg3=question(badges="")), "genau eine Stufe")

    def test_two_levels(self):
        self.assertError(doc(jg3=question(badges=F + " [.badge.advanced]#Advanced#")), "genau eine Stufe")

    def test_unclosed_badge(self):
        self.assertError(doc(jg3=question(badges="[.badge.foundation]#Foundation")), "nicht mit # abgeschlossen")

    def test_matura_numbers(self):
        self.assertEqual([], self.errors(doc(jg3=question(badges=F + " [.badge.matura]#Matura 15, 29#"))))

    def test_matura_number_unknown(self):
        self.assertError(doc(jg3=question(badges=F + " [.badge.matura]#Matura 28, 32#")), "Maturanummer 32 gibt es nicht")

    def test_matura_text_refused(self):
        self.assertError(doc(jg3=question(badges=F + " [.badge.matura]#Matura 28 Titel#")), "nur Nummern")

    def test_solution_missing_is_listed(self):
        for empty in ("", ".Lösung\n[%collapsible]\n====\n\n====\n"):
            errors, missing, _ = check(doc(jg3=question(solution=empty)))
            self.assertEqual([], errors)
            self.assertEqual(1, len(missing))

    def test_solution_only_code_counts(self):
        code = ".Lösung\n[%collapsible]\n====\n[source,shell]\n----\nls\n----\n====\n"
        self.assertEqual([], check(doc(jg3=question(solution=code)))[1])

    def test_prerequisite_needs_solution(self):
        self.assertError(doc(pre=question(solution="")), "brauchen eine Lösung")

    def test_outside_needs_neither_level_nor_solution(self):
        errors, missing, _ = check(doc(outside=question(badges="", solution="")))
        self.assertEqual(([], []), (errors, missing))

    def test_question_outside_topic(self):
        self.assertError(doc(jg3=question(topic="")), "nicht in einer Gruppe und einem Thema")

    def test_question_on_topic_level(self):
        self.assertError(doc(jg3=f"[#q]\n=== Frage {F}\n"), "Ebene ====")

    def test_group_order(self):
        self.assertError(doc(tail="[#jahrgang-5]\n== 5\n[#jahrgang-4]\n== 4\n"), "aufeinander folgen")

    def test_promised_anchor(self):
        self.assertError(doc(), "zugesagte Adresse #_git fehlt", ["_git"])
        self.assertEqual([], self.errors(doc(jg3="[#t]\n=== T\n\n* [[_git]]Text\n"), ["_git"]))

    def test_headings_in_listings_are_ignored(self):
        listing = "[#t]\n=== T\n\n----\n==== keine Frage\n[#x]\n----\n"
        self.assertEqual([], self.errors(doc(jg3=listing)))


if __name__ == "__main__":
    unittest.main()
