# Reference answer checker

This small Python tool compares each sentence in an AI answer with sentences in a reference document. It labels claims as supported, partly supported, or unsupported, and prints the closest reference sentence with a reason. It checks numbers and negation when there is enough word overlap to show the sentences are about the same thing.

## Run it

Put `REFERENCE:` and `ANSWER:` sections in the text files under `examples/`, then run all examples with:

```sh
python checker.py --demo
```

Run the tests with `python -m unittest -v`.

## Limitations

This is a simple word-overlap checker, not a language model. It can miss paraphrases, misunderstand context, or choose an imperfect evidence sentence. It does not prove a claim is true; review its verdicts, especially for important answers.
