<script setup>
import { ref } from 'vue'

const apiKey = ref('')
const provider = ref('openai')

const age = ref('')
const gender = ref('')
const interests = ref('')
const personality = ref('')
const relation = ref('')
const budgetMin = ref('')
const budgetMax = ref('')
const occasion = ref('')
const extraInfo = ref('')
const nIdeas = ref(10)

const loading = ref(false)
const error = ref('')
const ideas = ref([])

const resetResults = () => {
  error.value = ''
  ideas.value = []
}

const generateIdeas = async () => {
  resetResults()

  if (!apiKey.value) {
    error.value = 'Merci de renseigner votre clé API.'
    return
  }

  if (!age.value) {
    error.value = "Merci d'indiquer l'âge de la personne."
    return
  }

  loading.value = true

  try {
    const payload = {
      api_key: apiKey.value.trim(),
      provider: provider.value,
      age: Number(age.value),
      gender: gender.value || null,
      interests: interests.value
        ? interests.value.split(',').map((s) => s.trim()).filter(Boolean)
        : [],
      personality: personality.value || null,
      relation: relation.value || null,
      budget_min: budgetMin.value ? Number(budgetMin.value) : null,
      budget_max: budgetMax.value ? Number(budgetMax.value) : null,
      occasion: occasion.value || null,
      extra_info: extraInfo.value || null,
      n_ideas: Number(nIdeas.value) || 10
    }

    const response = await fetch('https://idea-generator-backend.fly.dev', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    })

    if (!response.ok) {
      const text = await response.text()
      throw new Error(`Erreur API (${response.status}) : ${text}`)
    }

    const data = await response.json()
    ideas.value = data.ideas || []
  } catch (e) {
    console.error(e)
    error.value =
      e?.message ||
      "Une erreur est survenue lors de la génération des idées. Vérifie ta clé API et le provider."
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h1>Générateur d'idées cadeaux</h1>
      <p class="subtitle">
        Décris la personne à qui tu veux faire un cadeau, choisis ton provider d'IA, et laisse l'outil
        te proposer des idées sur mesure.
      </p>

      <div class="form-grid">
        <div class="form-section">
          <div class="section-header">
            <span class="section-kicker">Configuration</span>
            <h2>Provider & clé API</h2>
            <p>On utilise ta clé uniquement côté back, elle n'est jamais stockée.</p>
          </div>

          <label class="field">
            <span>Provider LLM</span>
            <select v-model="provider">
              <option value="openai">OpenAI (gpt-4o-mini)</option>
              <option value="mistral">Mistral</option>
              <option value="gemini">Gemini</option>
              <option value="claude">Claude</option>
            </select>
          </label>

          <label class="field">
            <span>Clé API du provider</span>
            <input
              type="password"
              v-model="apiKey"
              placeholder="Colle ici ta clé API (elle ne quitte pas ton navigateur et ton back)"
            />
          </label>
        </div>

        <div class="form-section">
          <div class="section-header">
            <span class="section-kicker">Profil</span>
            <h2>À qui est destiné le cadeau ?</h2>
            <p>Plus tu es précis, plus les suggestions seront pertinentes.</p>
          </div>

          <div class="field-row">
            <label class="field">
              <span>Âge *</span>
              <input type="number" v-model="age" min="0" max="120" placeholder="Ex. 28" />
            </label>

            <label class="field">
              <span>Genre (facultatif)</span>
              <input type="text" v-model="gender" placeholder="Ex. femme, homme, non-binaire..." />
            </label>
          </div>

          <label class="field">
            <span>Centres d'intérêt</span>
            <input
              type="text"
              v-model="interests"
              placeholder="Liste séparée par des virgules (ex. photo, jeux vidéo, randonnée)"
            />
          </label>

          <label class="field">
            <span>Personnalité</span>
            <input
              type="text"
              v-model="personality"
              placeholder="Ex. introverti, créatif, aventurière, très sociable..."
            />
          </label>

          <label class="field">
            <span>Votre lien</span>
            <input type="text" v-model="relation" placeholder="Ex. meilleure amie, collègue, partenaire" />
          </label>

          <div class="field-row">
            <label class="field">
              <span>Budget min.</span>
              <input type="number" v-model="budgetMin" min="0" placeholder="Ex. 20" />
            </label>
            <label class="field">
              <span>Budget max.</span>
              <input type="number" v-model="budgetMax" min="0" placeholder="Ex. 80" />
            </label>
          </div>

          <label class="field">
            <span>Occasion</span>
            <input type="text" v-model="occasion" placeholder="Ex. anniversaire, Noël, remerciement..." />
          </label>

          <label class="field">
            <span>Infos supplémentaires</span>
            <textarea
              rows="3"
              v-model="extraInfo"
              placeholder="Contraintes, passions précises, choses à éviter, etc."
            ></textarea>
          </label>

          <label class="field">
            <span>Nombre d'idées</span>
            <input type="number" v-model="nIdeas" min="1" max="30" />
          </label>
        </div>
      </div>

      <button class="primary-btn" :disabled="loading" @click="generateIdeas">
        <span class="btn-glow"></span>
        <span class="btn-label" v-if="loading">Génération en cours...</span>
        <span class="btn-label" v-else>Générer des idées de cadeaux</span>
      </button>

      <p v-if="error" class="error">
        {{ error }}
      </p>
    </div>

    <div v-if="ideas.length" class="results-card">
      <div class="results-header">
        <div>
          <h2>Idées de cadeaux proposées</h2>
          <p>{{ ideas.length }} suggestions personnalisées pour cette personne.</p>
        </div>
        <span class="pill">{{ ideas.length }} idées</span>
      </div>
      <ul class="ideas-list">
        <li v-for="(idea, index) in ideas" :key="index" class="idea-item">
          <div class="idea-header">
            <span class="idea-index">#{{ index + 1 }}</span>
            <h3>{{ idea.title }}</h3>
          </div>
          <p class="idea-description">{{ idea.description }}</p>
          <div class="idea-meta">
            <span v-if="idea.category" class="badge">{{ idea.category }}</span>
            <span v-if="idea.price_hint" class="badge secondary">{{ idea.price_hint }}</span>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.page {
  max-width: 960px;
  margin: 0 auto;
  padding: 2.5rem 1.75rem 3.25rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.card,
.results-card {
  position: relative;
  background:
    radial-gradient(circle at top left, rgba(56, 189, 248, 0.05), transparent 55%),
    radial-gradient(circle at top right, rgba(129, 140, 248, 0.07), transparent 55%),
    #020617;
  border-radius: 18px;
  padding: 1.9rem 1.7rem;
  box-shadow: var(--shadow-soft);
  border: 1px solid var(--border-subtle);
  overflow: hidden;
}

.card h1 {
  margin: 0;
  font-size: 2rem;
  letter-spacing: -0.03em;
}

.subtitle {
  margin-top: 0.5rem;
  margin-bottom: 1.5rem;
  color: var(--text-muted);
  font-size: 0.98rem;
  max-width: 34rem;
}

.form-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 2fr);
  gap: 1.5rem;
  margin-bottom: 1.5rem;
}

.section-header {
  margin-bottom: 1rem;
}

.section-header h2 {
  margin: 0.15rem 0 0.25rem;
  font-size: 1.02rem;
  letter-spacing: -0.02em;
}

.section-header p {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.section-kicker {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.1rem 0.55rem;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.32);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #e5e7eb;
  background: linear-gradient(to right, rgba(15, 23, 42, 0.8), rgba(15, 23, 42, 0.4));
}

.form-section h2 {
  margin-top: 0;
  margin-bottom: 0.75rem;
  font-size: 1.1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  margin-bottom: 0.75rem;
  font-size: 0.9rem;
}

.field span {
  color: #e5e7eb;
  font-weight: 500;
}

.field-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}

input,
select,
textarea {
  background: rgba(15, 23, 42, 0.95);
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  padding: 0.65rem 0.8rem;
  color: #f9fafb;
  font-size: 0.9rem;
  outline: none;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    background 0.15s ease,
    transform 0.05s ease;
}

textarea {
  resize: vertical;
}

input::placeholder,
textarea::placeholder {
  color: #6b7280;
}

input:focus,
select:focus,
textarea:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent-ring);
  background: rgba(15, 23, 42, 1);
  transform: translateY(-0.5px);
}

.primary-btn {
  width: 100%;
  padding: 0.9rem 1.2rem;
  background: transparent;
  border-radius: 999px;
  border: none;
  color: #fff;
  font-weight: 600;
  font-size: 0.98rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
  position: relative;
  overflow: hidden;
  isolation: isolate;
  transition:
    transform 0.12s ease,
    box-shadow 0.12s ease,
    filter 0.12s ease,
    background 0.12s ease;
}

.btn-glow {
  position: absolute;
  inset: 2px;
  border-radius: inherit;
  background: linear-gradient(135deg, #6366f1, #8b5cf6, #22d3ee);
  opacity: 0.95;
  z-index: -1;
}

.btn-label {
  position: relative;
  z-index: 1;
}

.primary-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 18px 40px rgba(79, 70, 229, 0.5);
  filter: brightness(1.05);
}

.primary-btn:active:not(:disabled) {
  transform: translateY(0);
  box-shadow: none;
}

.primary-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error {
  margin-top: 0.75rem;
  color: #fecaca;
  background: rgba(248, 113, 113, 0.12);
  border-radius: 10px;
  padding: 0.7rem 0.9rem;
  font-size: 0.9rem;
}

.results-card h2 {
  margin-top: 0;
  margin-bottom: 0.25rem;
}

.results-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.results-header p {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.pill {
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  font-size: 0.78rem;
  border: 1px solid rgba(148, 163, 184, 0.4);
  color: #e5e7eb;
  background: rgba(15, 23, 42, 0.9);
}

.ideas-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.idea-item {
  padding: 0.9rem 1rem;
  border-radius: 12px;
  background: rgba(15, 23, 42, 0.85);
  border: 1px solid rgba(148, 163, 184, 0.2);
}

.idea-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.idea-index {
  font-size: 0.8rem;
  color: #9ca3af;
}

.idea-header h3 {
  margin: 0;
  font-size: 1rem;
}

.idea-description {
  margin: 0.4rem 0 0.6rem;
  font-size: 0.92rem;
  color: #e5e7eb;
}

.idea-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  font-size: 0.75rem;
  background: rgba(56, 189, 248, 0.1);
  color: #7dd3fc;
}

.badge.secondary {
  background: rgba(139, 92, 246, 0.12);
  color: #c4b5fd;
}

@media (max-width: 800px) {
  .form-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .field-row {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
