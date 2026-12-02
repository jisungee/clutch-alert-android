package com.clutchalarm.app.ui

import com.clutchalarm.app.BuildConfig
import org.junit.Assert.*
import org.junit.Test

class DiagnosticBuildTest {
    @Test fun diagnosticsNeverEnableInRelease() {
        if (!BuildConfig.DEBUG) assertFalse(BuildConfig.QA_DIAGNOSTICS)
    }
    @Test fun everyBuildUsesProductionLoginCopy() {
        assertEquals("로그인", BuildUiContent.loginLabel)
    }
}
