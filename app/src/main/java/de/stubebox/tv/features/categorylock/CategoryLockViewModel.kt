package de.stubebox.tv.features.categorylock

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import de.stubebox.tv.core.categorylock.CategoryLockClosed
import de.stubebox.tv.core.categorylock.CategoryLockFlow
import de.stubebox.tv.core.categorylock.CategoryLockUi
import de.stubebox.tv.core.categorylock.PinAttemptLimiters
import de.stubebox.tv.core.categorylock.PinDoor
import de.stubebox.tv.core.categorylock.SealedCategoryAction
import de.stubebox.tv.core.customize.CategoryUnlockSession
import de.stubebox.tv.core.customize.CustomizationStore
import de.stubebox.tv.core.database.dao.CategoryDao
import de.stubebox.tv.core.database.dao.ProfileDao
import de.stubebox.tv.core.launcher.LauncherIntegrationRepository
import de.stubebox.tv.core.live.LiveKey
import de.stubebox.tv.core.model.MediaType
import de.stubebox.tv.core.settings.SettingsRepository

/** Core's [CategoryLockFlow] for the Live TV, Movies and Series screens, which each show their own prompts. */
class CategoryLockViewModel(
    settings: SettingsRepository,
    profileDao: ProfileDao,
    categoryDao: CategoryDao,
    customize: CustomizationStore,
    session: CategoryUnlockSession,
    limiters: PinAttemptLimiters,
    private val launcher: LauncherIntegrationRepository,
) : ViewModel() {
    private val flow = CategoryLockFlow(
        viewModelScope, settings, profileDao, categoryDao, customize, session, limiters.of(PinDoor.CATEGORY), onLocksChanged = ::refreshHomeRows,
    )

    val ui: StateFlow<CategoryLockUi> = flow.ui
    val closed: SharedFlow<CategoryLockClosed> = flow.closed

    /** A PIN popup is up: the category sheet behind it must not close when it loses focus. */
    val prompting: Boolean get() = flow.prompting

    fun open(type: MediaType, key: LiveKey, then: SealedCategoryAction? = null) = flow.open(type, key, then)
    fun toggleLock(type: MediaType, key: LiveKey) = flow.toggleLock(type, key)
    fun submit(pin: String) = flow.submit(pin)
    fun dismiss() = flow.dismiss()

    /**
     * The TV home's Watch Next and Recent rows leave out locked categories, so a lock change republishes
     * them. A launcher that refuses the write must not undo the lock: the failure is logged and the lock stands.
     */
    private suspend fun refreshHomeRows(pid: Long) {
        runCatching { launcher.refreshProfile(pid) }
            .onFailure { t -> Log.w(TAG, "home rows refresh after a lock change failed profile=$pid", t) }
    }
}

private const val TAG = "CategoryLock"
