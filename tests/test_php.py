import unittest

from devpro import review


def problems(code):
    return [f[2] for f in review.check("<?php\n" + code, ".php")]


class Php(unittest.TestCase):
    def check(self, word, bad, good):
        for code in bad:
            self.assertTrue(any(word in p for p in problems(code)), code)
        for code in good:
            self.assertFalse(any(word in p for p in problems(code)), code)

    def test_sql(self):
        self.check("injeção de SQL",
                   ['$wpdb->query("DELETE FROM t WHERE id = $id");',
                    '$wpdb->get_results("SELECT * FROM {$wpdb->posts} WHERE ID = {$_GET[\'id\']}");',
                    'mysqli_query($db, "SELECT * FROM users WHERE name = \'" . $name . "\'");',
                    "$q = 'select * from t where id=' . $id;"],
                   ['$wpdb->get_results($wpdb->prepare("SELECT * FROM $table WHERE id = %d", $id));',
                    '$wpdb->prepare(\n  "SELECT * FROM $table WHERE id = %d", $id);',
                    '$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts}");',
                    '// $q = "select * from t where id=$id";',
                    '$wpdb->query("DELETE FROM `{$table}`");',
                    '$sql = "INSERT INTO {$table} ({$cols}) VALUES " . implode(", ", $marks);',
                    '$wpdb->get_row("SELECT * FROM {$table} WHERE is_active = 1 ORDER BY id DESC LIMIT 1");',
                    "__('Select a date', $domain);",
                    'foreach ($wpdb->get_results("SELECT a FROM $t", ARRAY_A) as $p) $m[$p["a"]] = $p;'])

    def test_xss(self):
        self.check("XSS",
                   ["echo $_GET['q'];", '<input value="<?= $_POST[\'name\'] ?>">', "echo 'Oi ' . $_REQUEST['n'];",
                    'echo $_SERVER["PHP_SELF"];'],
                   ["echo esc_html($_GET['q']);", "echo htmlspecialchars(trim($_GET['q']), ENT_QUOTES);",
                    "echo isset($_GET['a']) ? 'on' : '';", "echo (int) $_GET['page'];", "echo sanitize_url($_GET['to']);", "$q = $_GET['q'];"])

    def test_csrf(self):
        self.check("CSRF",
                   ["update_option('cor', $_POST['cor']);", '$wpdb->insert($t, ["n" => $_POST["n"]]);'],
                   ["check_admin_referer('salvar'); update_option('cor', $_POST['cor']);",
                    "echo esc_html($_GET['q']);", "update_option('versao', '2');",
                    "$x = $_GET['ver']; update_option('a', 1);",
                    "gz_checar(); update_option('cor', $_POST['cor']);"])


if __name__ == "__main__":
    unittest.main()
