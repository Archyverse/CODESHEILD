// Educational content is kept separate from runtime status and measured experiment data.
import { Link } from 'react-router-dom';
import { useExperiments } from './researchHooks';
import { Badge, ErrorBox } from '../components/shared';

interface ModelGuide {
  id: string;
  name: string;
  family: string;
  idea: string;
  representation: string;
  training: string;
  output: string;
  strengths: string;
  limitations: string;
  role: string;
  example: string;
  source: string;
  sourceName: string;
}
const traditional: ModelGuide[] = [
  {
    id: 'logistic',
    name: 'Logistic regression',
    family: 'Linear classifier',
    idea: 'Despite its name, logistic regression is used here for classification. It learns a weight for each code feature and class. The experiment can predict either 12 categories or the binary SAFE/VULNERABLE label.',
    representation:
      'Character TF-IDF features: overlapping sequences of 2–4 characters, with at most 20,000 features. Frequent but uninformative patterns receive less weight.',
    training:
      'The runner tries regularization strengths C = 0.5 and 2.0. Class-balanced weights reduce the dominance of SAFE examples. Validation macro F1 chooses C; the selected model is then evaluated on test.',
    output:
      'One label such as SAFE or SQL_INJECTION. Softmax scores are available, but are not automatically calibrated probabilities.',
    strengths:
      'Fast to train, compact, and relatively interpretable. The ML Lab shows the highest positive character-pattern coefficients for each class.',
    limitations:
      'A linear combination of short text patterns cannot reliably understand data flow, long-range relationships, or whether a security check actually protects a sink.',
    role: 'A lightweight reference model. Its selected binary CrossVul version supplies the experimental second opinion in Hybrid scanning; the rule score remains unchanged.',
    example:
      'Fragments shared by execute(...) and SQL syntax can receive positive SQL_INJECTION weights. Those fragments alone do not establish an exploitable query.',
    source: 'https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression',
    sourceName: 'scikit-learn: logistic regression',
  },
  {
    id: 'svm',
    name: 'Linear SVM',
    family: 'Maximum-margin classifier',
    idea: 'A support vector machine learns decision boundaries that separate classes with a large margin. LinearSVC uses one-vs-rest classification: each label is separated from the other labels.',
    representation:
      'The same character TF-IDF vectors as logistic regression, so the comparison changes the classifier while keeping feature extraction consistent.',
    training:
      'The runner compares C = 0.5 and 2.0, with class-balanced weights and a fixed random seed. Lower C permits more training errors in exchange for stronger regularization.',
    output:
      'The class with the strongest decision score. A margin is not a probability; this project does not relabel SVM margins as model confidence.',
    strengths:
      'Often effective for sparse text features and small datasets. It is efficient and exposes linear feature coefficients.',
    limitations:
      'It still depends on surface patterns rather than program semantics. It does not produce calibrated probabilities without an additional, independently validated calibration step.',
    role: 'Tests whether a margin-based objective works better than logistic regression on the same features and split.',
    example:
      'The model may separate code containing pickle.loads from ordinary JSON parsing by assigning different weights to their character patterns.',
    source: 'https://scikit-learn.org/stable/modules/svm.html',
    sourceName: 'scikit-learn: support vector machines',
  },
  {
    id: 'naive_bayes',
    name: 'Complement Naive Bayes',
    family: 'Statistical text classifier',
    idea: 'Complement Naive Bayes estimates feature statistics using examples outside each class. This variation of Naive Bayes is designed for text classification and can handle imbalanced classes better than the basic multinomial variant.',
    representation:
      'Non-negative character TF-IDF features. It treats the feature contributions approximately independently when combining evidence.',
    training:
      'The runner compares smoothing alpha = 0.1 and 1.0 on validation. Smoothing prevents unseen feature counts from dominating the calculation.',
    output:
      'The highest-scoring class. Normalized scores should not be interpreted as calibrated security probabilities.',
    strengths:
      'Very quick to train, inexpensive at inference time, and useful as a simple statistical baseline.',
    limitations:
      'Code fragments are strongly related to one another, so the independence approximation is unrealistic. Overlapping n-grams can repeat the same evidence.',
    role: 'Provides a low-complexity comparison: a transformer should justify its extra cost against this simple model.',
    example:
      'The statistical association of innerHTML-related fragments with XSS may help classification, but the model does not prove that the assigned value is untrusted.',
    source: 'https://scikit-learn.org/stable/modules/naive_bayes.html#complement-naive-bayes',
    sourceName: 'scikit-learn: Complement Naive Bayes',
  },
  {
    id: 'random_forest',
    name: 'Random forest',
    family: 'Ensemble of decision trees',
    idea: 'A random forest trains many decision trees on bootstrapped samples, considering subsets of features. Combining their predictions reduces dependence on a single tree.',
    representation:
      'The same TF-IDF feature space. Individual trees split on character-pattern weights, allowing some nonlinear combinations of features.',
    training:
      'The experiment uses 100 trees, balanced class weights, one CPU thread, and max_depth = 8 or no explicit depth limit. Validation selects depth; the fixed seed supports repeatability.',
    output:
      'An aggregate class prediction from the trees. Tree vote/probability estimates are not proof of vulnerability.',
    strengths:
      'Can represent nonlinear feature interactions and gives a useful comparison against the two linear classifiers.',
    limitations:
      'Sparse, high-dimensional text is not always its strongest setting. With few examples, trees can memorize patterns; memory and inference cost can exceed simpler baselines.',
    role: 'Checks whether a nonlinear classical method improves results enough to justify its cost.',
    example:
      'A tree may combine a shell-related fragment with a user-input fragment. That is still a learned association, not source-to-sink analysis.',
    source: 'https://scikit-learn.org/stable/modules/ensemble.html#forest',
    sourceName: 'scikit-learn: random forests',
  },
];
const pretrained: ModelGuide[] = [
  {
    id: 'bert-tiny',
    name: 'BERT Tiny',
    family: 'Small pretrained transformer encoder',
    idea: 'A compact bidirectional BERT model with two transformer layers and hidden size 128. It starts from general-language pretrained weights and learns a task-specific classification head during fine-tuning.',
    representation:
      'WordPiece subword tokens, token embeddings and positional information. Self-attention lets a token use information from other tokens in the bounded code window.',
    training:
      'The bert-tiny preset loads prajjwal1/bert-tiny, adds a task-specific head, and fine-tunes using class-weighted cross-entropy. The CrossVul binary run used three CPU epochs, batch size 16, learning rate 0.00005, and restored the best validation macro-F1 checkpoint.',
    output:
      'The task-specific logits become a single-label prediction and softmax scores. In the lab, this is evaluated independently from static rules.',
    strengths:
      'The most practical pretrained experiment for a small CPU machine. The current configured classifier has about 4.39 million parameters, far fewer than CodeBERT.',
    limitations:
      'It was not pretrained specifically on source code. The uncased tokenizer can lose case information that matters in code. The current patch-window labels are noisy and its held-out result is weak.',
    role: 'A real pretrained transfer-learning experiment. Its measured report, when present, is separate from deployment; appearing in the ML Lab does not activate it for scans.',
    example:
      'Attention can combine nearby input and execution tokens, but it does not establish the precise data flow that the static AST rules record.',
    source: 'https://huggingface.co/prajjwal1/bert-tiny',
    sourceName: 'BERT Tiny model card',
  },
  {
    id: 'distilbert',
    name: 'DistilBERT',
    family: 'Distilled pretrained transformer encoder',
    idea: 'DistilBERT compresses knowledge from a larger BERT teacher during pretraining. Its six-layer encoder offers a middle ground between a tiny encoder and a larger model.',
    representation:
      'An uncased WordPiece tokenizer and contextual subword representations, bounded to 256 tokens in this project.',
    training:
      'The distilbert preset loads distilbert/distilbert-base-uncased and fine-tunes a task-specific classification head with the same weighted loss and validation checkpoint selection. It is a configured experiment, not an automatically downloaded runtime dependency.',
    output: 'A single class and softmax scores. No text is generated.',
    strengths:
      'A useful efficiency comparison for transfer learning. Pretrained contextual representations can capture more context than independent character n-grams.',
    limitations:
      'General-language pretraining does not provide code-specific semantics. It is larger than BERT Tiny, loses case distinctions, and needs more representative labeled code to evaluate fairly.',
    role: 'An optional pretrained comparison. No trained result is claimed until a matching experiment report has actually been generated.',
    example:
      'Compare whether a larger contextual encoder improves held-out macro F1 enough to justify its extra model size and CPU latency.',
    source: 'https://huggingface.co/distilbert/distilbert-base-uncased',
    sourceName: 'DistilBERT model card',
  },
  {
    id: 'codebert',
    name: 'CodeBERT',
    family: 'Code-pretrained transformer encoder',
    idea: 'CodeBERT uses a RoBERTa-style encoder pretrained on natural language and programming-language data. It has 12 transformer layers with hidden size 768; it is an encoder rather than a chat or code-generation model.',
    representation:
      'Byte-level BPE subword tokens preserve a different vocabulary and casing behavior from the uncased BERT models. A classification head maps the contextual representation to the chosen task labels.',
    training:
      'The codebert preset loads microsoft/codebert-base, adds the classification head, and fine-tunes with weighted cross-entropy. The default is 3 epochs, batch size 4, learning rate 0.00002, early stopping and best validation macro-F1 selection. A separate GPU environment is preferable.',
    output:
      'A vulnerability category or SAFE with model confidence. Static rules remain responsible for file paths, line numbers, CWE details and remediation.',
    strengths:
      'Code-oriented pretraining makes it a relevant hypothesis to test against general-language encoders and TF-IDF models.',
    limitations:
      'Larger memory and compute cost. Pretraining on code does not mean pretrained vulnerability detection. Full CodeBERT training has not been claimed here, and it may still miss issues or overfit a small dataset.',
    role: 'The code-specific transformer preset and optional ONNX deployment path. Only measured runs should be compared; a configured backbone is not a trained security model.',
    example:
      'The project can test whether code-specific pretraining improves classification over BERT Tiny while reporting the increase in inference cost.',
    source: 'https://huggingface.co/microsoft/codebert-base',
    sourceName: 'CodeBERT model card',
  },
];
function Guide({
  model,
  measured,
  loaded,
  statusKnown,
}: {
  model: ModelGuide;
  measured: boolean;
  loaded: boolean;
  statusKnown: boolean;
}) {
  return (
    <article className="card model-guide" id={`guide-${model.id}`}>
      <div className="guide-heading">
        <div>
          <small>{model.family}</small>
          <h3>{model.name}</h3>
        </div>
        <Badge
          value={
            loaded
              ? 'Loaded for scanning'
              : !statusKnown
                ? 'Status unavailable'
                : measured
                  ? 'Measured experiment'
                  : 'Training preset'
          }
        />
      </div>
      <p>{model.idea}</p>
      <dl className="guide-definitions">
        <dt>How code becomes features</dt>
        <dd>{model.representation}</dd>
        <dt>How we train it</dt>
        <dd>{model.training}</dd>
        <dt>What it returns</dt>
        <dd>{model.output}</dd>
        <dt>Why include it?</dt>
        <dd>{model.strengths}</dd>
        <dt>What it cannot tell us</dt>
        <dd>{model.limitations}</dd>
        <dt>Role in CodeShield</dt>
        <dd>{model.role}</dd>
      </dl>
      <div className="guide-example">
        <b>Example interpretation</b>
        <p>{model.example}</p>
      </div>
      <a className="text-link" href={model.source} target="_blank" rel="noreferrer">
        {model.sourceName} ↗
      </a>
    </article>
  );
}
export function Methodology({ activeVersion }: { activeVersion: string | null }) {
  const q = useExperiments();
  const measured = new Set(q.data?.experiments.map((r) => r.id.replace(/^crossvul-/, '')) ?? []);
  return (
    <>
      <nav className="method-nav" aria-label="Methodology sections">
        <a href="#pipeline">Pipeline</a>
        <a href="#traditional">Traditional ML</a>
        <a href="#pretrained">Pretrained transformers</a>
        <a href="#evaluation">Evaluation</a>
        <Link to="/model/lab">Measured experiments →</Link>
      </nav>
      <ErrorBox error={q.error} />
      {q.isPending && <p role="status">Loading measured experiment status…</p>}
      <section id="pipeline" className="card detail-section">
        <div className="eyebrow">TWO RELATED WORKFLOWS</div>
        <h2>Scanning code and studying models</h2>
        <p>
          The scanner and the ML Lab answer different questions. The scanner provides traceable
          evidence. The lab measures how different algorithms classify labeled code snippets.
        </p>
        <div className="method-flow">
          <div>
            <b>Scanner</b>
            <span>
              Source → static rules → candidate evidence → optional local classifier → confidence
              adjustment → report
            </span>
          </div>
          <div>
            <b>Research</b>
            <span>
              Labeled pairs → group-aware split → train → choose settings on validation → evaluate
              once on test → compare errors and cost
            </span>
          </div>
        </div>
        <h3>Static rules are not a trained model</h3>
        <p>
          Python AST parsing and selected JS/TS patterns identify risky calls and limited data flow.
          Their explanations, CWE mappings and safer examples are authored in the rule registry.
          They do not learn from the dataset. A classifier only enriches an existing finding; it
          never invents a location or silently deletes high-severity evidence.
        </p>
        <h3>One supervised classification task</h3>
        <p>
          The original classroom fixtures use 12 labels: SAFE, SQL_INJECTION, XSS,
          COMMAND_INJECTION, PATH_TRAVERSAL, HARDCODED_SECRET, UNSAFE_EVAL, UNSAFE_DESERIALIZATION,
          WEAK_CRYPTOGRAPHY, INSECURE_RANDOMNESS, SSRF or INSECURE_CONFIGURATION. Real snippets can
          contain multiple issues, which this single-label research setup does not fully represent.
          The new CrossVul run uses two labels, SAFE and VULNERABLE, because the publisher provides
          patch pairs but the supported-language sample is too small for credible per-category
          training.
        </p>
        <h3>Shared input, different representations</h3>
        <pre className="safe-code">{'language: python\ncode:\n<bounded source snippet>'}</pre>
        <p>
          Expected labels, human explanations and fixes are excluded from model input. Classical
          models turn text into character TF-IDF vectors; transformers tokenize it into subwords. In
          scan inference, the sink is placed first so the 256-token truncation preserves the
          evidence.
        </p>
      </section>
      <section id="traditional" className="method-section">
        <div className="eyebrow">TRAINED FROM THE LABELED DATA</div>
        <h2>Traditional machine-learning models</h2>
        <p>
          All four classifiers use the same split and character TF-IDF representation. TF-IDF weighs
          how often a short pattern occurs in a snippet against how common it is across training
          snippets. The vocabulary is fitted on training data only, preventing validation and test
          text from influencing feature selection.
        </p>
        <div className="two-cols">
          {traditional.map((m) => (
            <Guide
              key={m.id}
              model={m}
              measured={measured.has(m.id)}
              loaded={
                m.id === 'logistic' && Boolean(activeVersion?.startsWith('crossvul-logistic'))
              }
              statusKnown={Boolean(q.data)}
            />
          ))}
        </div>
      </section>
      <section id="pretrained" className="method-section">
        <div className="eyebrow">TRANSFER LEARNING WITH SELF-ATTENTION</div>
        <h2>Pretrained transformer models</h2>
        <p>
          Pretraining learns reusable representations from large corpora. Fine-tuning adapts those
          weights and a new classification head to our labels. Self-attention computes how strongly
          tokens relate to other tokens in the input; it is not a verified explanation of an
          exploit.
        </p>
        <p>
          All presets use class-weighted cross-entropy, a fixed seed and early stopping. An optional
          frozen-encoder experiment trains only the head, helping test whether updating the
          pretrained representation adds value. Softmax gives relative class scores, not a
          calibrated probability that code is exploitable.
        </p>
        {pretrained.map((m) => (
          <Guide
            key={m.id}
            model={m}
            statusKnown={Boolean(q.data)}
            measured={measured.has(m.id)}
            loaded={Boolean(activeVersion?.startsWith(`${m.id}-`))}
          />
        ))}
      </section>
      <section id="evaluation" className="card detail-section">
        <div className="eyebrow">EXPERIMENTAL METHOD</div>
        <h2>What makes a comparison fair?</h2>
        <ol className="method-steps">
          <li>
            <b>Keep related examples together.</b> Vulnerable and fixed versions share a group.
            Duplicate families cannot cross train, validation and test.
          </li>
          <li>
            <b>Fit only on training data.</b> TF-IDF vocabulary and classifier weights do not use
            test examples. Transformer pretraining is disclosed separately.
          </li>
          <li>
            <b>Choose settings on validation.</b> Traditional models use a small two-setting search.
            Transformers restore the epoch with the highest validation macro F1.
          </li>
          <li>
            <b>Report the test result without tuning against it.</b> The ML Lab displays the
            selected model’s mistakes, class scores, artifact size and warmed CPU latency. Different
            dataset fingerprints are flagged as non-comparable.
          </li>
          <li>
            <b>Discuss uncertainty.</b> The original 88 classroom fixtures are demonstration data.
            The CrossVul experiment contains 1,444 retained patch windows after filtering; 284
            belong to unseen test repositories. A changed line is not necessarily the vulnerable
            line, so these scores do not prove accuracy on real scanner alerts.
          </li>
        </ol>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Measure</th>
                <th>Meaning</th>
                <th>Why it matters</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Accuracy</td>
                <td>Correct predictions / all predictions</td>
                <td>Easy to read, but can hide poor minority-class detection.</td>
              </tr>
              <tr>
                <td>Precision</td>
                <td>Correct predictions for a label / all predictions of that label</td>
                <td>How many alerts of that category are correctly classified?</td>
              </tr>
              <tr>
                <td>Recall</td>
                <td>Correct predictions for a label / all examples of that label</td>
                <td>How many labeled issues of that category were found?</td>
              </tr>
              <tr>
                <td>Macro F1</td>
                <td>Mean of per-class harmonic means of precision and recall</td>
                <td>Gives each class equal weight; used for model selection.</td>
              </tr>
              <tr>
                <td>False-positive rate</td>
                <td>SAFE examples predicted vulnerable / all SAFE examples</td>
                <td>Measures unnecessary security alerts in binary safe/vulnerable terms.</td>
              </tr>
              <tr>
                <td>Confusion matrix</td>
                <td>Counts of actual vs predicted labels</td>
                <td>Shows which categories are confused with each other.</td>
              </tr>
              <tr>
                <td>CPU latency and size</td>
                <td>Warmed mean/p95 single-snippet latency and saved artifact bytes</td>
                <td>Helps judge low-spec deployment cost alongside accuracy.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <h3>Interpretability and limitations</h3>
        <p>
          Linear coefficients show global learned associations. They are not a causal explanation of
          a vulnerability. No attention heatmap or SHAP explanation is claimed here. Static evidence
          remains the explanation for scanner findings.
        </p>
        <h3>Research models vs deployment</h3>
        <p>
          The lab reads saved reports and does not load every model into memory. Hybrid scanning
          loads one local classifier. The selected CrossVul logistic model adds a binary second
          opinion, while its weak evaluation result keeps rule confidence unchanged. Optional ONNX
          exports use numerical-parity checks; int8 quantization is accepted only within a 0.02
          absolute validation macro-F1 drop.
        </p>
        <h3>Test-only random transformer</h3>
        <p>
          The tiny random RoBERTa checkpoint used in automated pipeline tests is separate from
          pretrained BERT Tiny. It verifies training/export mechanics and has no useful security
          quality. It is excluded from the research comparison unless deliberately registered as a
          test artifact.
        </p>
        <Link className="button primary" to="/model/lab">
          Explore the actual experiments →
        </Link>
      </section>
    </>
  );
}
