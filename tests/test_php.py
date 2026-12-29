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

    def test_permission(self):
        self.check("REST",
                   ["register_rest_route('a/v1', '/x', array('methods' => 'POST', 'callback' => 'f'));",
                    "register_rest_route('a/v1', '/x', ['methods' => 'POST', 'callback' => 'f', 'permission_callback' => '__return_true']);"],
                   ["register_rest_route('a/v1', '/x', ['permission_callback' => function () { return current_user_can('edit_posts'); }]);",
                    "register_rest_route('a/v1', '/x', ['methods' => 'GET', 'permission_callback' => '__return_true']);",
                    "register_rest_route($ns, $uri, $args);"])
        self.check("AJAX",
                   ["add_action('wp_ajax_salvar', 'salvar');"],
                   ["add_action('wp_ajax_nopriv_ver', 'ver');",
                    "add_action('wp_ajax_salvar', 's'); function s() { if (!current_user_can('manage_options')) wp_die(); }"])

    def test_upload(self):
        self.check("Arquivo enviado",
                   ["move_uploaded_file($_FILES['f']['tmp_name'], $to);"],
                   ["$t = wp_check_filetype($name); move_uploaded_file($tmp, $to);",
                    "$e = pathinfo($name, PATHINFO_EXTENSION); move_uploaded_file($tmp, $to);",
                    "// move_uploaded_file($a, $b);", "public function move_uploaded_file($from, $to) {}", "$fs->move_uploaded_file($a, $b);"])


if __name__ == "__main__":
    unittest.main()
