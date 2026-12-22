// Update the existing SIRE slides in place, preserving their template objects.
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';

const workspaceDir = path.resolve('presentation');
const skillDir = '/Users/deepusingla/.codex/plugins/cache/openai-primary-runtime/presentations/26.921.10847/skills/presentations';
const sourcePath = path.join(workspaceDir, 'output/CodeShield_SIRE_Presentation_v3.pptx');
const finalPath = path.join(workspaceDir, 'output/CodeShield_SIRE_Presentation_Updated.pptx');
const stagingDir = path.join(workspaceDir, 'build');
await fs.mkdir(stagingDir, { recursive: true });
const presentation = await PresentationFile.importPptx(await FileBlob.load(sourcePath));

function replace(slideNumber, name, value) {
  const slide = presentation.slides.getItem(slideNumber - 1);
  const shape = slide.shapes.items.find((item) => item.name === name);
  if (!shape) throw new Error(`Missing ${name} on slide ${slideNumber}`);
  shape.text.replace(shape.text.toString(), value);
}

for (let slideNumber = 2; slideNumber <= 13; slideNumber += 1) {
  replace(slideNumber, 'Date Placeholder 10', '24 Sep 2026');
}
replace(6, 'bullet-4', 'Local Hybrid inference: scikit-learn on CPU; ONNX remains optional.');

[
  'CrossVul: 1,444 windows; 998 train, 162 validation, 284 test.',
  'Repositories and duplicate code stay in separate splits.',
  'TF-IDF feeds four traditional classifiers.',
  'BERT Tiny was fine-tuned; DistilBERT and CodeBERT heads were trained.',
  'Hybrid adds a logistic-regression second opinion to rule findings.',
].forEach((value, index) => replace(8, `bullet-${index}`, value));
replace(8, 'image-caption', 'Current CodeShield ML Lab comparison');
const screenshot = presentation.slides.getItem(7).images.items[1];
const frame = screenshot.frame;
await screenshot.replace({
  blob: await fs.readFile(path.join(workspaceDir, 'assets/ml-lab-table-slide.jpg')),
  contentType: 'image/jpeg',
  alt: 'CrossVul model comparison in the CodeShield ML Lab',
});
screenshot.frame = frame;

replace(9, 'Title 1', 'CrossVul Model Results');
replace(9, 'result-note', '284 test windows from unseen repositories. Hybrid shows a model label but keeps rule scores unchanged.');
const table = presentation.slides.getItem(8).tables.items[0];
table.insertRows({ index: 7, count: 1 });
const values = [
  ['Model', 'Val. F1', 'Test F1', 'Test FPR'],
  ['Logistic regression', '0.648', '0.595', '43.0%'],
  ['Linear SVM', '0.666', '0.591', '44.4%'],
  ['Complement Naive Bayes', '0.614', '0.562', '26.1%'],
  ['Random forest', '0.648', '0.551', '51.4%'],
  ['BERT Tiny', '0.499', '0.500', '37.3%'],
  ['DistilBERT head only', '0.450', '0.495', '45.8%'],
  ['CodeBERT head only', '0.415', '0.444', '10.6%'],
];
values.forEach((row, i) => row.forEach((value, j) => table.cells.set(i, j, value)));
table.rows.forEach((row) => { row.height = 43; });

[
  'Patch windows are weak labels, not proof that each line is vulnerable.',
  'The best test macro F1 was 0.595; logistic regression had 43% false positives.',
  'Larger pretrained encoders did not improve this binary task.',
  'Hybrid preserves rule findings and scores, with a local fallback.',
].forEach((value, index) => replace(10, `bullet-${index}`, value));
[
  'Built a local scanner with validated uploads and scan history.',
  'Implemented 15 rules with reviewable source evidence.',
  'Separated repositories across train, validation and test.',
  'Trained and compared four traditional and three pretrained models.',
  'Integrated a CPU-friendly Hybrid second opinion with honest limits.',
].forEach((value, index) => replace(11, `bullet-${index}`, value));
[
  'CodeShield provides 15 explainable rules for local code review.',
  'Seven CrossVul models were measured; best test macro F1 was 0.595.',
  'Hybrid displays a model second opinion without changing rule scores.',
  'Future work needs precise labels, broader tests and calibrated scores.',
].forEach((value, index) => replace(12, `bullet-${index}`, value));
[
  'CrossVul dataset: Zenodo DOI 10.5281/zenodo.4734050',
  'CodeShield README and Models and Methodology document',
  'scikit-learn User Guide and MITRE CWE reference',
  'Hugging Face model cards: BERT Tiny, DistilBERT and CodeBERT',
].forEach((value, index) => replace(13, `bullet-${index}`, value));
presentation.slides.getItem(8).speakerNotes.textFrame.setText(
  'CrossVul dataset: https://zenodo.org/records/4734050. Values are from the seven local reports in ml/reports/experiments/crossvul-*.json. The test split contains 284 windows from unseen repositories. These patch-derived labels are weak and do not establish field accuracy.',
);

const candidatePath = path.join(stagingDir, 'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
const { finalizePresentation } = await import(
  pathToFileURL(path.join(skillDir, 'container_tools/artifact_tool_utils.mjs')).href
);
const result = await finalizePresentation({
  workspaceDir,
  candidatePath,
  finalPath,
  explicitTotalSlideCount: 14,
  requiredNativeTableOwnerSlides: [9],
  pythonExecutable: '/Users/deepusingla/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3',
  integrityValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--require-native-table-slide', '9'],
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, 'validation.json'),
});
console.log(finalPath, result?.ok ?? 'validated');
