import{createApp as r}from"/static/base/melodiJS/index.js";import{router as c}from"./router.js";import{store as e}from"./store.js";function u(){const s=document.getElementById("melodi-accounting-i18n");if(!s)return{};try{return JSON.parse(s.textContent||"{}")}catch{return{}}}function b(s,n="currentColor"){const i=window._url;return typeof i=="function"?i("icons",{name:s,fill:n}):`/static_base_icons?name=${encodeURIComponent(s)}&fill=${encodeURIComponent(n)}`}function o(){const s=(window.location.hash||"").replace(/^#/,"");let n="entries";s.startsWith("/accounts")?n="accounts":s.startsWith("/journals")?n="journals":s.startsWith("/balance")&&(n="balance"),e.commit("SET_TAB",n)}function l(){const s=document.getElementById("melodi-accounting-app");if(!s)return;const n=u();o(),window.addEventListener("hashchange",o);const i=r({data(){return{i18n:n,modal:"none",entryForm:{journal_id:"",label:"",auto_post:!0,lines:[{account_id:"",label:"",debit:"0",credit:"0"},{account_id:"",label:"",debit:"0",credit:"0"}]},accountForm:{code:"",name:"",account_type:"asset"},journalForm:{code:"",name:"",journal_type:"misc"},accountsPage:1,accountsPerPage:20,journalsPage:1,journalsPerPage:20,balancePage:1,balancePerPage:20}},computed:{state(){return e.state},sourceModules(){const t=new Set;for(const a of e.state.entries)a.source_module&&t.add(a.source_module);return Array.from(t).sort()},journalMap(){const t={};for(const a of e.state.journals)t[a.id]=a;return t},pagedAccounts(){const t=e.state.accounts||[];return window.melodi?.pagination?.slice(t,this.accountsPage,this.accountsPerPage)??t.slice((this.accountsPage-1)*this.accountsPerPage,this.accountsPage*this.accountsPerPage)},pagedJournals(){const t=e.state.journals||[];return window.melodi?.pagination?.slice(t,this.journalsPage,this.journalsPerPage)??t.slice((this.journalsPage-1)*this.journalsPerPage,this.journalsPage*this.journalsPerPage)},pagedBalanceRows(){const t=e.state.trialBalance?.rows||[];return window.melodi?.pagination?.slice(t,this.balancePage,this.balancePerPage)??t.slice((this.balancePage-1)*this.balancePerPage,this.balancePage*this.balancePerPage)}},methods:{iconUrl:b,switchTab(t){e.commit("SET_TAB",t),c.push(`/${t}`)},journalLabel(t){const a=this.journalMap[t];return a?`${a.code} \u2014 ${a.name}`:t},statusLabel(t){return this.i18n[`status_${t}`]||t},statusBadgeClass(t){return t==="posted"?"ds-badge-success":t==="reversed"?"ds-badge-danger":"ds-badge-warning"},openModal(t){t==="entry"&&(!this.entryForm.journal_id&&e.state.journals.length>0&&(this.entryForm.journal_id=e.state.journals[0].id),e.state.accounts.length>=2&&(this.entryForm.lines[0].account_id||(this.entryForm.lines[0].account_id=e.state.accounts[0].id),this.entryForm.lines[1].account_id||(this.entryForm.lines[1].account_id=e.state.accounts[1].id))),this.modal=t},closeModal(){this.modal="none"},addEntryLine(){this.entryForm.lines.push({account_id:e.state.accounts[0]?.id||"",label:"",debit:"0",credit:"0"})},updateEntryLine(t,a,d){this.entryForm.lines[t]&&(this.entryForm.lines[t][a]=d)},removeEntryLine(t){this.entryForm.lines.length>2&&this.entryForm.lines.splice(t,1)},onSearchChange(t){e.commit("SET_SEARCH",t?.target?.value??""),e.dispatch("fetchAll")},onJournalFilterChange(t){e.commit("SET_JOURNAL_FILTER",t?.target?.value??""),e.dispatch("fetchAll")},onStatusFilterChange(t){e.commit("SET_STATUS_FILTER",t?.target?.value??""),e.dispatch("fetchAll")},onSourceFilterChange(t){e.commit("SET_SOURCE_FILTER",t?.target?.value??""),this.balancePage=1,e.dispatch("fetchAll")},onEntriesPageChange(t){e.commit("SET_ENTRIES_PAGE",t),e.dispatch("fetchEntries")},onEntriesPerPageChange(t){e.commit("SET_ENTRIES_PER_PAGE",t),e.dispatch("fetchEntries")},onAccountsPageChange(t){this.accountsPage=t},onAccountsPerPageChange(t){this.accountsPerPage=t,this.accountsPage=1},onJournalsPageChange(t){this.journalsPage=t},onJournalsPerPageChange(t){this.journalsPerPage=t,this.journalsPage=1},onBalancePageChange(t){this.balancePage=t},onBalancePerPageChange(t){this.balancePerPage=t,this.balancePage=1},async submitEntry(){await e.dispatch("createEntry",{payload:{journal_id:this.entryForm.journal_id,label:this.entryForm.label,auto_post:this.entryForm.auto_post,lines:this.entryForm.lines.map(a=>({account_id:a.account_id,label:a.label||this.entryForm.label,debit:a.debit||0,credit:a.credit||0}))},successMessage:this.i18n.saved_ok||"Enregistr\xE9."})&&(this.modal="none",this.entryForm.label="",this.entryForm.lines=[{account_id:e.state.accounts[0]?.id||"",label:"",debit:"0",credit:"0"},{account_id:e.state.accounts[1]?.id||"",label:"",debit:"0",credit:"0"}])},async submitAccount(){await e.dispatch("createAccount",{payload:{...this.accountForm},successMessage:this.i18n.saved_ok||"Compte cr\xE9\xE9."})&&(this.modal="none",this.accountForm={code:"",name:"",account_type:"asset"})},async submitJournal(){await e.dispatch("createJournal",{payload:{...this.journalForm},successMessage:this.i18n.saved_ok||"Journal cr\xE9\xE9."})&&(this.modal="none",this.journalForm={code:"",name:"",journal_type:"misc"})},async doPost(t){await e.dispatch("postEntry",{id:t,successMessage:this.i18n.posted_ok||"Valid\xE9e."})},async doReverse(t){window.confirm(this.i18n.confirm_reverse||"Contrepasser ?")&&await e.dispatch("reverseEntry",{id:t,successMessage:this.i18n.reversed_ok||"Contrepass\xE9e."})},async doDeleteEntry(t){window.confirm(this.i18n.confirm_delete||"Supprimer ?")&&await e.dispatch("deleteEntry",{id:t,successMessage:this.i18n.deleted_ok||"Supprim\xE9e."})},async doDeleteAccount(t){window.confirm(this.i18n.confirm_delete||"Supprimer ?")&&await e.dispatch("deleteAccount",{id:t,successMessage:this.i18n.deleted_ok||"Supprim\xE9."})},async doDeleteJournal(t){window.confirm(this.i18n.confirm_delete||"Supprimer ?")&&await e.dispatch("deleteJournal",{id:t,successMessage:this.i18n.deleted_ok||"Supprim\xE9."})},async doSeed(){await e.dispatch("seedDefaults",this.i18n.seeded_ok||"Initialis\xE9.")}},template:`
      <div class="acc-container">
        <div class="acc-header">
          <div>
            <h1 class="acc-header-title">[[ i18n.title ]]</h1>
            <p class="acc-header-subtitle">[[ i18n.subtitle ]]</p>
          </div>
          <div class="acc-header-actions">
            <button type="button" class="ds-btn ds-btn-secondary" @click="doSeed" :disabled="state.seeding">
              [[ i18n.btn_seed ]]
            </button>
            <button type="button" class="ds-btn ds-btn-secondary" @click="openModal('account')">
              [[ i18n.btn_new_account ]]
            </button>
            <button type="button" class="ds-btn ds-btn-secondary" @click="openModal('journal')">
              [[ i18n.btn_new_journal ]]
            </button>
            <button type="button" class="ds-btn ds-btn-primary" @click="openModal('entry')" :disabled="state.journals.length === 0 || state.accounts.length < 2">
              [[ i18n.btn_new_entry ]]
            </button>
          </div>
        </div>

        <div class="row g-3 mt-1">
          <div class="col-6 col-md-3">
            <div class="ds-card acc-kpi-card">
              <span class="acc-kpi-label">[[ i18n.kpi_entries ]]</span>
              <span class="acc-kpi-value">[[ state.stats.entries ]]</span>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ds-card acc-kpi-card">
              <span class="acc-kpi-label">[[ i18n.kpi_posted ]]</span>
              <span class="acc-kpi-value">[[ state.stats.posted_entries ]]</span>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ds-card acc-kpi-card">
              <span class="acc-kpi-label">[[ i18n.kpi_draft ]]</span>
              <span class="acc-kpi-value">[[ state.stats.draft_entries ]]</span>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="ds-card acc-kpi-card">
              <span class="acc-kpi-label">[[ i18n.kpi_volume ]]</span>
              <span class="acc-kpi-value">[[ state.stats.posted_volume ]]</span>
            </div>
          </div>
        </div>

        <div class="acc-tabs mt-3">
          <button type="button" class="ds-btn acc-tab-btn" :class="state.activeTab === 'entries' ? 'ds-btn-primary' : 'ds-btn-ghost'" @click="switchTab('entries')">
            <img :src="iconUrl('receipt_long', state.activeTab === 'entries' ? 'white' : 'currentColor')" alt="" width="16" height="16" />
            <span>[[ i18n.tab_entries ]] ([[ state.totalEntries ]])</span>
          </button>
          <button type="button" class="ds-btn acc-tab-btn" :class="state.activeTab === 'accounts' ? 'ds-btn-primary' : 'ds-btn-ghost'" @click="switchTab('accounts')">
            <img :src="iconUrl('account_tree', state.activeTab === 'accounts' ? 'white' : 'currentColor')" alt="" width="16" height="16" />
            <span>[[ i18n.tab_accounts ]] ([[ state.accounts.length ]])</span>
          </button>
          <button type="button" class="ds-btn acc-tab-btn" :class="state.activeTab === 'journals' ? 'ds-btn-primary' : 'ds-btn-ghost'" @click="switchTab('journals')">
            <img :src="iconUrl('book', state.activeTab === 'journals' ? 'white' : 'currentColor')" alt="" width="16" height="16" />
            <span>[[ i18n.tab_journals ]] ([[ state.journals.length ]])</span>
          </button>
          <button type="button" class="ds-btn acc-tab-btn" :class="state.activeTab === 'balance' ? 'ds-btn-primary' : 'ds-btn-ghost'" @click="switchTab('balance')">
            <img :src="iconUrl('balance', state.activeTab === 'balance' ? 'white' : 'currentColor')" alt="" width="16" height="16" />
            <span>[[ i18n.tab_balance ]]</span>
          </button>
        </div>

        <div v-if="state.error" class="ds-alert ds-alert-danger mt-3">[[ state.error ]]</div>

        <!-- Onglet \xC9critures -->
        <div v-if="state.activeTab === 'entries'" class="ds-card p-3 mt-3">
          <div class="acc-toolbar mb-3">
            <input type="search" class="ds-input" :value="state.search" :placeholder="i18n.search_placeholder" @change="onSearchChange" />
            <select class="ds-input" :value="state.journalFilter" @change="onJournalFilterChange">
              <option value="">[[ i18n.filter_all_journals ]]</option>
              <option v-for="j in state.journals" :key="j.id" :value="j.id">[[ j.code ]] \u2014 [[ j.name ]]</option>
            </select>
            <select class="ds-input" :value="state.statusFilter" @change="onStatusFilterChange">
              <option value="">[[ i18n.filter_all_statuses ]]</option>
              <option value="draft">[[ i18n.status_draft ]]</option>
              <option value="posted">[[ i18n.status_posted ]]</option>
              <option value="reversed">[[ i18n.status_reversed ]]</option>
            </select>
            <select class="ds-input" :value="state.sourceFilter" @change="onSourceFilterChange">
              <option value="">[[ i18n.filter_all_sources ]]</option>
              <option v-for="src in sourceModules" :key="src" :value="src">[[ src ]]</option>
            </select>
          </div>

          <div class="acc-table-wrap">
            <table class="ds-table w-100">
              <thead>
                <tr>
                  <th>[[ i18n.col_reference ]]</th>
                  <th>[[ i18n.col_journal ]]</th>
                  <th>[[ i18n.col_label ]]</th>
                  <th>[[ i18n.col_debit ]]</th>
                  <th>[[ i18n.col_credit ]]</th>
                  <th>[[ i18n.col_status ]]</th>
                  <th>[[ i18n.col_origin ]]</th>
                  <th>[[ i18n.col_actions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!state.loading && state.entries.length === 0">
                  <td colspan="8" class="text-center py-4">[[ i18n.empty_entries ]]</td>
                </tr>
                <tr v-for="e in state.entries" :key="e.id">
                  <td><code>[[ e.reference ]]</code></td>
                  <td>[[ journalLabel(e.journal_id) ]]</td>
                  <td>[[ e.label ]]</td>
                  <td>[[ e.total_debit ]] [[ e.currency_code ]]</td>
                  <td>[[ e.total_credit ]] [[ e.currency_code ]]</td>
                  <td>
                    <span class="ds-badge" :class="statusBadgeClass(e.status)">[[ statusLabel(e.status) ]]</span>
                  </td>
                  <td>
                    <a v-if="e.source_url" :href="e.source_url" class="acc-origin-badge" :class="e.source_module !== 'melodi_accounting' ? 'acc-origin-badge--external' : ''">[[ e.source_module ]]</a>
                    <span v-else class="acc-origin-badge" :class="e.source_module !== 'melodi_accounting' ? 'acc-origin-badge--external' : ''">[[ e.source_module ]]</span>
                  </td>
                  <td class="d-flex gap-2">
                    <button v-if="e.status === 'draft'" type="button" class="ds-btn ds-btn-sm ds-btn-primary" @click="doPost(e.id)">[[ i18n.btn_post ]]</button>
                    <button v-if="e.status === 'posted'" type="button" class="ds-btn ds-btn-sm ds-btn-secondary" @click="doReverse(e.id)">[[ i18n.btn_reverse ]]</button>
                    <button v-if="e.status === 'draft'" type="button" class="ds-btn ds-btn-sm ds-btn-danger" @click="doDeleteEntry(e.id)">[[ i18n.btn_delete ]]</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <ds-pagination
            :page="state.entriesPage"
            :per-page="state.entriesPerPage"
            :total="state.totalEntries"
            @page-change="onEntriesPageChange($event.detail.page)"
            @per-page-change="onEntriesPerPageChange($event.detail.perPage)"
          ></ds-pagination>
        </div>

        <!-- Onglet Plan Comptable -->
        <div v-if="state.activeTab === 'accounts'" class="ds-card p-3 mt-3">
          <div class="acc-table-wrap">
            <table class="ds-table w-100">
              <thead>
                <tr>
                  <th>[[ i18n.col_code ]]</th>
                  <th>[[ i18n.col_name ]]</th>
                  <th>[[ i18n.col_type ]]</th>
                  <th>[[ i18n.col_origin ]]</th>
                  <th>[[ i18n.col_actions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!state.loading && state.accounts.length === 0">
                  <td colspan="5" class="text-center py-4">[[ i18n.empty_accounts ]]</td>
                </tr>
                <tr v-for="a in pagedAccounts" :key="a.id">
                  <td><code>[[ a.code ]]</code></td>
                  <td>[[ a.name ]]</td>
                  <td>[[ a.account_type ]]</td>
                  <td><span class="acc-origin-badge" :class="a.source_module !== 'melodi_accounting' ? 'acc-origin-badge--external' : ''">[[ a.source_module ]]</span></td>
                  <td><button type="button" class="ds-btn ds-btn-sm ds-btn-danger" @click="doDeleteAccount(a.id)">[[ i18n.btn_delete ]]</button></td>
                </tr>
              </tbody>
            </table>
          </div>
          <ds-pagination
            :page="accountsPage"
            :per-page="accountsPerPage"
            :total="state.accounts.length"
            @page-change="onAccountsPageChange($event.detail.page)"
            @per-page-change="onAccountsPerPageChange($event.detail.perPage)"
          ></ds-pagination>
        </div>

        <!-- Onglet Journaux -->
        <div v-if="state.activeTab === 'journals'" class="ds-card p-3 mt-3">
          <div class="acc-table-wrap">
            <table class="ds-table w-100">
              <thead>
                <tr>
                  <th>[[ i18n.col_code ]]</th>
                  <th>[[ i18n.col_name ]]</th>
                  <th>[[ i18n.col_type ]]</th>
                  <th>[[ i18n.col_origin ]]</th>
                  <th>[[ i18n.col_actions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!state.loading && state.journals.length === 0">
                  <td colspan="5" class="text-center py-4">[[ i18n.empty_journals ]]</td>
                </tr>
                <tr v-for="j in pagedJournals" :key="j.id">
                  <td><code>[[ j.code ]]</code></td>
                  <td>[[ j.name ]]</td>
                  <td>[[ j.journal_type ]]</td>
                  <td><span class="acc-origin-badge" :class="j.source_module !== 'melodi_accounting' ? 'acc-origin-badge--external' : ''">[[ j.source_module ]]</span></td>
                  <td><button type="button" class="ds-btn ds-btn-sm ds-btn-danger" @click="doDeleteJournal(j.id)">[[ i18n.btn_delete ]]</button></td>
                </tr>
              </tbody>
            </table>
          </div>
          <ds-pagination
            :page="journalsPage"
            :per-page="journalsPerPage"
            :total="state.journals.length"
            @page-change="onJournalsPageChange($event.detail.page)"
            @per-page-change="onJournalsPerPageChange($event.detail.perPage)"
          ></ds-pagination>
        </div>

        <!-- Onglet Balance G\xE9n\xE9rale -->
        <div v-if="state.activeTab === 'balance'" class="ds-card p-3 mt-3">
          <div class="acc-balance-banner mb-3">
            <div>
              <strong>[[ i18n.col_debit ]] :</strong> [[ state.trialBalance.total_debit ]]
              &nbsp;|&nbsp;
              <strong>[[ i18n.col_credit ]] :</strong> [[ state.trialBalance.total_credit ]]
            </div>
            <span class="ds-badge" :class="state.trialBalance.is_balanced ? 'ds-badge-success' : 'ds-badge-danger'">
              [[ state.trialBalance.is_balanced ? i18n.balance_ok : i18n.balance_ko ]]
            </span>
          </div>

          <div class="acc-table-wrap">
            <table class="ds-table w-100">
              <thead>
                <tr>
                  <th>[[ i18n.col_code ]]</th>
                  <th>[[ i18n.col_name ]]</th>
                  <th>[[ i18n.col_type ]]</th>
                  <th>[[ i18n.col_debit ]]</th>
                  <th>[[ i18n.col_credit ]]</th>
                  <th>[[ i18n.col_balance ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!state.loading && state.trialBalance.rows.length === 0">
                  <td colspan="6" class="text-center py-4">[[ i18n.empty_balance ]]</td>
                </tr>
                <tr v-for="r in pagedBalanceRows" :key="r.account_id">
                  <td><code>[[ r.code ]]</code></td>
                  <td>[[ r.name ]]</td>
                  <td>[[ r.account_type ]]</td>
                  <td>[[ r.debit ]]</td>
                  <td>[[ r.credit ]]</td>
                  <td><strong>[[ r.balance ]]</strong></td>
                </tr>
              </tbody>
            </table>
          </div>
          <ds-pagination
            :page="balancePage"
            :per-page="balancePerPage"
            :total="state.trialBalance.rows.length"
            @page-change="onBalancePageChange($event.detail.page)"
            @per-page-change="onBalancePerPageChange($event.detail.perPage)"
          ></ds-pagination>
        </div>

        <!-- Modale Nouvelle \xC9criture -->
        <div v-if="modal === 'entry'" class="acc-modal-backdrop" @click.self="closeModal">
          <form class="ds-card acc-modal-dialog" @submit.prevent="submitEntry">
            <h3 class="mb-3">[[ i18n.modal_entry_title ]]</h3>
            <div class="row g-3">
              <div class="col-12 col-md-5">
                <label class="ds-label">[[ i18n.field_journal ]]</label>
                <select class="ds-input w-100" v-model="entryForm.journal_id" required>
                  <option v-for="j in state.journals" :key="j.id" :value="j.id">[[ j.code ]] \u2014 [[ j.name ]]</option>
                </select>
              </div>
              <div class="col-12 col-md-7">
                <label class="ds-label">[[ i18n.field_label ]]</label>
                <input type="text" class="ds-input w-100" v-model="entryForm.label" required />
              </div>
            </div>

            <div class="mt-3">
              <div v-for="(ln, idx) in entryForm.lines" :key="idx" class="row g-2 mb-2 align-items-end">
                <div class="col-12 col-md-5">
                  <label class="ds-label" v-if="idx === 0">[[ i18n.field_account ]]</label>
                  <select class="ds-input w-100" :value="ln.account_id" @change="updateEntryLine(idx, 'account_id', $event.target.value)" required>
                    <option v-for="a in state.accounts" :key="a.id" :value="a.id">[[ a.code ]] \u2014 [[ a.name ]]</option>
                  </select>
                </div>
                <div class="col-5 col-md-3">
                  <label class="ds-label" v-if="idx === 0">[[ i18n.col_debit ]]</label>
                  <input type="number" step="0.01" min="0" class="ds-input w-100" :value="ln.debit" @input="updateEntryLine(idx, 'debit', $event.target.value)" />
                </div>
                <div class="col-5 col-md-3">
                  <label class="ds-label" v-if="idx === 0">[[ i18n.col_credit ]]</label>
                  <input type="number" step="0.01" min="0" class="ds-input w-100" :value="ln.credit" @input="updateEntryLine(idx, 'credit', $event.target.value)" />
                </div>
                <div class="col-2 col-md-1">
                  <button type="button" class="ds-btn ds-btn-sm ds-btn-ghost" @click="removeEntryLine(idx)" :disabled="entryForm.lines.length <= 2">\xD7</button>
                </div>
              </div>
              <button type="button" class="ds-btn ds-btn-sm ds-btn-secondary mt-1" @click="addEntryLine">+ [[ i18n.btn_add_line ]]</button>
            </div>

            <div class="mt-3">
              <label class="d-inline-flex align-items-center gap-2">
                <input type="checkbox" v-model="entryForm.auto_post" />
                <span>[[ i18n.field_auto_post ]]</span>
              </label>
            </div>

            <div class="acc-modal-footer">
              <button type="button" class="ds-btn ds-btn-secondary" @click="closeModal">[[ i18n.btn_cancel ]]</button>
              <button type="submit" class="ds-btn ds-btn-primary" :disabled="state.saving">[[ i18n.btn_save ]]</button>
            </div>
          </form>
        </div>

        <!-- Modale Nouveau Compte -->
        <div v-if="modal === 'account'" class="acc-modal-backdrop" @click.self="closeModal">
          <form class="ds-card acc-modal-dialog" @submit.prevent="submitAccount">
            <h3 class="mb-3">[[ i18n.modal_account_title ]]</h3>
            <div class="row g-3">
              <div class="col-12 col-md-4">
                <label class="ds-label">[[ i18n.field_code ]]</label>
                <input type="text" class="ds-input w-100" v-model="accountForm.code" required />
              </div>
              <div class="col-12 col-md-8">
                <label class="ds-label">[[ i18n.field_name ]]</label>
                <input type="text" class="ds-input w-100" v-model="accountForm.name" required />
              </div>
              <div class="col-12">
                <label class="ds-label">[[ i18n.field_type ]]</label>
                <select class="ds-input w-100" v-model="accountForm.account_type">
                  <option value="asset">asset</option>
                  <option value="liability">liability</option>
                  <option value="equity">equity</option>
                  <option value="income">income</option>
                  <option value="expense">expense</option>
                </select>
              </div>
            </div>
            <div class="acc-modal-footer">
              <button type="button" class="ds-btn ds-btn-secondary" @click="closeModal">[[ i18n.btn_cancel ]]</button>
              <button type="submit" class="ds-btn ds-btn-primary" :disabled="state.saving">[[ i18n.btn_save ]]</button>
            </div>
          </form>
        </div>

        <!-- Modale Nouveau Journal -->
        <div v-if="modal === 'journal'" class="acc-modal-backdrop" @click.self="closeModal">
          <form class="ds-card acc-modal-dialog" @submit.prevent="submitJournal">
            <h3 class="mb-3">[[ i18n.modal_journal_title ]]</h3>
            <div class="row g-3">
              <div class="col-12 col-md-4">
                <label class="ds-label">[[ i18n.field_code ]]</label>
                <input type="text" class="ds-input w-100" v-model="journalForm.code" required />
              </div>
              <div class="col-12 col-md-8">
                <label class="ds-label">[[ i18n.field_name ]]</label>
                <input type="text" class="ds-input w-100" v-model="journalForm.name" required />
              </div>
              <div class="col-12">
                <label class="ds-label">[[ i18n.field_type ]]</label>
                <select class="ds-input w-100" v-model="journalForm.journal_type">
                  <option value="sale">sale</option>
                  <option value="purchase">purchase</option>
                  <option value="bank">bank</option>
                  <option value="cash">cash</option>
                  <option value="misc">misc</option>
                </select>
              </div>
            </div>
            <div class="acc-modal-footer">
              <button type="button" class="ds-btn ds-btn-secondary" @click="closeModal">[[ i18n.btn_cancel ]]</button>
              <button type="submit" class="ds-btn ds-btn-primary" :disabled="state.saving">[[ i18n.btn_save ]]</button>
            </div>
          </form>
        </div>
      </div>
    `});i.use(c),i.use(e),i.mount(s),e.dispatch("fetchAll")}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",l):l();
//# sourceMappingURL=app.js.map
