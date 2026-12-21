"""Source-only watcher example. Run from the checkout with python -m examples.rules."""
from dsr import Event, Kernel
from reasoning import Reasoner, Rule, fresh


def main():
    history = []
    kernel = Kernel(":memory:", "demo")
    rules = [Rule("json", "pickle")]
    reader = Reasoner(rules, kernel)
    try:
        for i, module in enumerate(("json", "json", "pickle"), 1):
            change = Event(str(i), f"file{i}", 1, module, i)
            history.append(change)
            kernel.apply([change])
            rev, answers, work = reader.sync()
            assert answers == fresh(history, rules)
            print(rev, module, answers, work)
    finally:
        kernel.close()


if __name__ == "__main__":
    main()
