# Public regression fixture

The bundled Git pack contains the commit, trees and blobs of more-itertools at `bafe069b729fc6456a603bd3a87483e50c36c852`. It is a single historical snapshot taken before the user opened issue 1336. Judge setup restores the original Git objects and checks the SHA-256 of the pack. [Git revision](https://github.com/more-itertools/more-itertools/tree/bafe069b729fc6456a603bd3a87483e50c36c852) · [Upstream MIT license](LICENSE)

The ticket supplied to the model contains the reported behavior and examples. The source issue also gives a causal explanation and a proposed direction; those paragraphs, the PR and any upstream fix were excluded from the input. The separate acceptance file translates the reported behavior into three assertions. The full existing upstream test suite is run independently from the unmodified tests directory. [Public issue](https://github.com/more-itertools/more-itertools/issues/1336)

The first model run used the generic CLI before the operator compared a proposed repair with the upstream tests. Later changes improve replay portability, recording and evidence validation. [Original CLI revision on the public branch](https://github.com/zcqsaz/repo-duty/commit/a07ac00)
