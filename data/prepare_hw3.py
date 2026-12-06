"""Восстановить шесть отобранных пар ДЗ3 из снимка SQLite RunBugRun."""

import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROWS = [
    (522306, 7236, "runtime_error", "NameError", "Условие обращается к неопределённому ks."),
    (862923, 24604, "wrong_answer", "", "Вторая часть среза пропускает пятый символ."),
    (
        833766,
        10253,
        "wrong_answer",
        "",
        "К вычисленной длине участка ошибочно прибавлено два.",
    ),
    (
        820071,
        27414,
        "wrong_answer",
        "",
        "При разных буквах печатается NO вместо требуемого D.",
    ),
    (348042, 20430, "wrong_answer", "", "Цикл включает индекс, равный длине строки."),
    (
        630506,
        2057,
        "wrong_answer",
        "",
        "Метод sort получен, но не вызван, крайние числа не упорядочены.",
    ),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    args = parser.parse_args()
    cases = []
    with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for bug, test, status, evidence, cause in ROWS:
            row = db.execute(
                """
                SELECT b.problem_id, b.split, b.buggy_code, b.fixed_code, p.text,
                       t.input, t.output
                FROM bugs b JOIN problems p ON p.problem_id=b.problem_id
                JOIN tests t ON t.problem_id=b.problem_id
                WHERE b.id=? AND t.test_id=? AND t.active=1 AND t.output IS NOT NULL
                  AND b.active=1 AND b.language=5 AND b.split IN (0,1,2)
                  AND length(trim(p.text))>0 AND length(trim(b.buggy_code))>0
                  AND length(trim(b.fixed_code))>0
            """,
                (bug, test),
            ).fetchone()
            if row is None:
                raise ValueError(f"В снимке нет пригодной пары {bug} с тестом {test}")
            pid, split, buggy, fixed, statement, stdin, expected = row
            cases.append(
                dict(
                    problem_id=pid,
                    statement=statement,
                    tests=[dict(id=test, stdin=stdin or "", expected=expected)],
                    bug_id=bug,
                    split="dev" if split == 0 else "test",
                    buggy=buggy,
                    fixed=fixed,
                    cause=cause,
                    observation=dict(
                        status=status, passed=0, total=1, evidence=evidence, failed_id=test
                    ),
                )
            )
    if len({c["problem_id"] for c in cases}) != len(cases):
        raise ValueError("В выборке повторяется задача")
    with args.db.open("rb") as source:
        checksum = hashlib.file_digest(source, "sha256").hexdigest()
    out = Path(__file__).with_name("hw3_sample.json")
    out.write_text(
        json.dumps(
            dict(kind="manually_traced_sample", database_sha256=checksum, cases=cases),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
