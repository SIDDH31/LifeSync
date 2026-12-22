# LifeSync attribution and scope

See [current rights](LICENSE) and the
[initial MIT grant](https://github.com/SIDDH31/LifeSync/blob/e9b6b592c2cdf88221fa269968cdca8df2abfe04/LICENSE).
The current notice leaves earlier grants and third-party terms intact.
Software, research data, fonts, icons and external models retain their own terms.

## Research comparisons

[The study comparison file](apps/api/study_weights.json) contains aggregate
values and coefficients. It contains no participant records. Its sources and
adaptations are documented in the [dataset register](docs/DATASETS.md) and
[model cards](docs/MODEL_CARDS.md).

- Jakub Kuzilek, Martin Hlosta and Zdenek Zdrahal,
  [Open University Learning Analytics Dataset](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The coursework comparison averages model outputs over prior submission
  patterns. Retain attribution and indicate changes when reusing the adaptation.
- [Flueckiger study via openESM](https://zenodo.org/records/22809512),
  [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
  Diary estimates use prior learning ratings and averaged development inputs.

Research archives, personal records, full trained pipelines and language
model weights are excluded. The [dataset catalog](docs/DATASET_CATALOG.md)
lists separate requirements for obtaining and using other studies. Some
sources restrict commercial use. A license for the application does not
grant rights to those datasets.

## Software and visuals

The [web lockfile](apps/web/package-lock.json), [API requirements](apps/api/requirements.txt)
and [database requirements](db/requirements.txt) identify dependencies.
Preserve the applicable license files and notices when distributing builds,
including those for Inter, Instrument Serif, Lucide and bundled software.
External container images and optional model downloads retain their own terms.

The [landscape](apps/web/tools/landscape.mjs) and [First Light](apps/web/tools/first-light.cjs)
scripts generate the original illustrations. Screenshots use fictional demo data.
