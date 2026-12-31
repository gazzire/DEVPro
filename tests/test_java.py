import unittest

from devpro import review

APP = '<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n<application {}>\n{}\n</application></manifest>'


def problems(code, suffix=".java"):
    return [f[2] for f in review.check(code, suffix)]


class Java(unittest.TestCase):
    def check(self, word, bad, good, suffix=".java"):
        for code in bad:
            self.assertTrue(any(word in p for p in problems(code, suffix)), code)
        for code in good:
            self.assertFalse(any(word in p for p in problems(code, suffix)), code)

    def test_sql(self):
        self.check("injeção de SQL",
                   ['db.rawQuery("SELECT * FROM t WHERE id = " + id, null);',
                    'String q = "delete from users where name=\'" + nome + "\'";',
                    'st.executeQuery("select a from t where b=" + pedido.getId());'],
                   ['db.rawQuery("SELECT * FROM t WHERE id = ?", args);',
                    'db.execSQL("DELETE FROM " + TABLE);', 'db.execSQL("DELETE FROM " + Banco.TABELA + " WHERE x = 1");',
                    '// db.execSQL("delete from t where a=" + a);'])

    def test_certificate(self):
        self.check("certificado",
                   ["public void checkServerTrusted(X509Certificate[] c, String a) { // ok\n }",
                    "public boolean verify(String h, SSLSession s) { return true; }",
                    "c.setHostnameVerifier((h, s) -> true);",
                    "public void onReceivedSslError(WebView v, SslErrorHandler h, SslError e) { h.proceed(); }"],
                   ["public void checkServerTrusted(X509Certificate[] c, String a) throws CertificateException { padrao.checkServerTrusted(c, a); }",
                    'String s = "ALLOW_ALL_HOSTNAME_VERIFIER";'])

    def test_simple(self):
        self.check("WebView", ["w.addJavascriptInterface(this, \"app\");", "s.setAllowFileAccessFromFileURLs(true);"],
                   ["s.setAllowFileAccessFromFileURLs(false);"])
        self.check("fracos", ['MessageDigest.getInstance("MD5")'], ['MessageDigest.getInstance("SHA-256")'])
        self.check("Criptografia", ['Cipher.getInstance("AES")', 'Cipher.getInstance("DES/CBC/PKCS5Padding")'],
                   ['Cipher.getInstance("AES/GCM/NoPadding")'])

    def test_command(self):
        self.check("Comando do sistema",
                   ['Runtime.getRuntime().exec("ping " + host);', 'new ProcessBuilder("sh", "-c", "cat " + arquivo);'],
                   ['Runtime.getRuntime().exec(new String[] {"ping", host});', 'executor.exec("oi " + nome);'])

    def test_empty_catch(self):
        self.check("catch vazio", ["try { a(); } catch (Exception e) { }"],
                   ["try { a(); } catch (Exception e) { /* porta já fechada */ }",
                    "try { a(); } catch (IOException ignored) {}", "try { a(); } catch (Exception e) { log(e); }"])

    def test_manifest(self):
        self.check("depuração", [APP.format('android:debuggable="true"', "")], [APP.format("", "")], ".xml")
        self.check("sem criptografia", [APP.format('android:usesCleartextTraffic="true"', "")],
                   [APP.format('<!-- android:usesCleartextTraffic="true" -->', ""), '<a usesCleartextTraffic="true"/>'], ".xml")
        self.check("outros aplicativos",
                   [APP.format("", '<service android:name=".S" android:exported="true"/>')],
                   [APP.format("", '<service android:name=".S" android:exported="false"/>'),
                    APP.format("", '<receiver android:name=".R" android:exported="true"><intent-filter/></receiver>'),
                    APP.format("", '<service android:name=".S" android:exported="true" android:permission="a.B"/>')], ".xml")


if __name__ == "__main__":
    unittest.main()
