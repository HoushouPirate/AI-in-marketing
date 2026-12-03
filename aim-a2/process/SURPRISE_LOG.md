# Surprise log (results that contradicted expectations)

1. **February 2018 late rate 14.1%** vs 2.8–4.6% in most 2017 months. Expected Validation to look like late 2017.
   Evidence: `artifacts/m3_model.md`, monthly late share.
2. **RJ is later than "Rest of Brazil"** (10.4% vs 8.2% in Train), although RJ is close to the SP seller base.
   Evidence: `artifacts/m2_customers.md`, late share by state group.
3. **Promised delivery is very generous**: median 23.8 days promised vs 11.0 actual, yet 5.6% still arrive late.
   Evidence: `artifacts/profile.csv`.
4. **The word list matched both learned methods** (final labels: macro-F1 word list 0.54, TF-IDF 0.54, LSA 0.55; on A-only labels the word list led 0.58). Expected TF-IDF to win clearly.
   With 100 labels the models cannot learn small classes (O, N). Evidence: `artifacts/m4_text.md`.
5. **Only 38% of reviews about lateness come from orders that were actually late** by the dataset's dates
   (some are "not received yet" written before delivery). Evidence: `artifacts/themes.md`.
