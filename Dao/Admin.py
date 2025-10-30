from sql_flask.MySQL_DB import ConMySQL
# from Da.index import get_total_articles, select_all  # 注释掉，因为我们将在下面定义所需函数
import math

newConMysql = ConMySQL()

# 定义一个全局的每页项目数，与 admin.html 保持一致
ITEMS_PER_PAGE = 5


# --- 1. 新的“仪表盘”数据获取函数 (推荐使用) ---

def get_admin_dashboard_data(article_page, user_page, limit=ITEMS_PER_PAGE):
    """
    一个函数获取 admin.html 页面所需的所有数据。
    这极大简化了视图函数 (route)。
    """
    data = {}
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                # 1. 获取文章总数和总页数
                cur.execute("SELECT COUNT(*) as total FROM article")
                article_total = cur.fetchone()['total']
                article_pages = math.ceil(article_total / limit)
                
                # 2. 获取当前页的文章数据
                article_offset = (article_page - 1) * limit
                sql_articles = """
                    SELECT id, title, username, date 
                    FROM article 
                    ORDER BY id DESC 
                    LIMIT %s OFFSET %s
                """
                cur.execute(sql_articles, (limit, article_offset))
                article_items = cur.fetchall()
                
                # 3. 获取用户总数和总页数 (排除所有管理员)
                cur.execute("SELECT COUNT(*) as total FROM users WHERE power != 1")
                user_total = cur.fetchone()['total']
                user_pages = math.ceil(user_total / limit)
                
                # 4. 获取当前页的用户数据
                user_offset = (user_page - 1) * limit
                sql_users = """
                    SELECT id, username, nick_name 
                    FROM users 
                    WHERE power != 1 
                    ORDER BY id DESC 
                    LIMIT %s OFFSET %s
                """
                cur.execute(sql_users, (limit, user_offset))
                user_items = cur.fetchall()

        # 5. 组装成前端期望的格式
        data = {
            "articleCount": article_total,
            "userCount": user_total,
            "articles": {
                "items": article_items,
                "page": article_page,
                "pages": article_pages
            },
            "users": {
                "items": user_items,
                "page": user_page,
                "pages": user_pages
            }
        }
        return data

    except Exception as e:
        print(f"Error in get_admin_dashboard_data: {e}")
        return None  # 返回 None 以便视图函数知道发生了错误


# --- 2. 登录与帮助函数 ---

def admin_check_user(username, password):
    """
    管理员登录验证
    """
    sql = """
        SELECT username, power from users where username = %s and pwd = %s;
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql, (username, password))
                result = cur.fetchone()
                return result if result else None
    except Exception as e:
        print("admin_check_user error: ", e)
        return None

def get_total_articles():
    """
    获取文章总数
    """
    sql = """
        select count(*) as total from article
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql)
                result = cur.fetchone()
                return result["total"] if result else 0
    except Exception as e:
        print("get_total_articles error: ", e)
        return 0

def get_total_users():
    """
    获取非管理员用户总数
    """
    sql = """
        select count(*) as total from users where power != 1
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql)
                result = cur.fetchone()
                return result["total"] if result else 0
    except Exception as e:
        print("get_total_users error: ", e)
        return 0


# --- 3. 文章 (Article) 管理 ---

def admin_select_allArt(limit, page):
    """
    管理员分页查询文章 (注意: 推荐使用 get_admin_dashboard_data)
    """
    offset = (page - 1) * limit
    sql = """
        select id, title, username, date from article order by id desc limit %s offset %s
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql, (limit, offset))
                result = cur.fetchall()
                return result if result else []
    except Exception as e:
        print("admin_select_allArt error: ", e)
        return []

def admin_select_content_by_id(title_id):
    """
    管理员根据 id 查询单篇文章的*所有*内容 (用于修改)
    """
    sql = """
        select * from article where id=%s
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql, (title_id,))
                result = cur.fetchone()
                return result if result else None
    except Exception as e:
        print("admin_select_content_by_id error: ", e)
        return None

def delete_article(id, title=""):
    """
    根据 ID 删除文章 (ON DELETE CASCADE 会自动处理评论和点赞)
    """
    sql = """
        delete from article where id=%s
    """
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                cur.execute(sql, (id,))
                db.commit()
                res = cur.rowcount
                return res if res else 0
    except Exception as e:
        db.rollback()
        print("delete_article error: ", e)
        return 0


# --- 4. 用户 (User) 管理 ---

def deleteUserById(user_id, username):
    """
    !! 重要修复 !!
    根据 ID 和 Username 删除用户，并*事务性*删除该用户的所有文章。
    """
    sql_delete_articles = "DELETE FROM article WHERE username = %s"
    sql_delete_user = "DELETE FROM users WHERE id = %s AND username = %s"
    
    try:
        with newConMysql.getConnect() as db:
            with db.cursor() as cur:
                # 1. 先删除该用户的所有文章
                # (这将触发 article 的 ON DELETE CASCADE，删除相关评论和点赞)
                cur.execute(sql_delete_articles, (username,))
                
                # 2. 再删除用户
                # (这将触发 users 的 ON DELETE CASCADE，删除相关聊天记录和点赞)
                cur.execute(sql_delete_user, (user_id, username))
                rows_affected = cur.rowcount
                
                if rows_affected == 0:
                    # 如果没有用户被删除 (例如id和username不匹配)，则回滚文章删除
                    db.rollback()
                    return 0
                
                # 3. 提交事务
                db.commit()
                return rows_affected
    except Exception as e:
        print(f"deleteUserById error: {e}")
        # 'with' 块在异常时应自动处理回滚 (取决于 ConMySQL 实现)
        # 但显式调用 db.rollback() (如果 db 变量可用) 会更安全
        return 0

def admin_users_(limit, page):
    """
    管理员分页查询用户 (注意: 推荐使用 get_admin_dashboard_data)
    """
    offset = (page - 1) * limit
    sql = """
        select id, username, nick_name, email, power from users 
        where power != 1 
        LIMIT %s offset %s
    """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql, (limit, offset,))
            result = cur.fetchall()
            return result if result else []
    except Exception as e:
        print(f"admin_users_ error: {e}")
        return []

def search_users(keyword):
    """
    根据昵称搜索用户
    """
    sql = """
        select u.id, u.nick_name, u.avatar, u.introduce as bio, u.username 
        from users as u 
        where nick_name like %s and u.power != 1
    """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql, (f"%{keyword}%",))
            result = cur.fetchall()
            return result if result else []
    except Exception as e:
        print(f"search_users error: {e}")
        return []

def select_userinfo_By_id(userid):
    """
    管理员根据 ID 查看特定用户信息 (用于修改)
    """
    sql = """
        select * from users where id=%s
    """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql, (userid,))
            result = cur.fetchone()
            return result if result else {}
    except Exception as e:
        print("select_userinfo_By_id error: ", e)
        return {}

def admin_update_user(uid, nickname, email, power):
    """
    管理员更新用户信息
    """
    sql = """
        update users set nick_name=%s, email=%s, power=%s where id=%s
    """
    try:
        with newConMysql.getConnect() as db:
            cur = db.cursor()
            cur.execute(sql, (nickname, email, power, uid))
            db.commit()
            res = cur.rowcount
            return res if res else 0
    except Exception as e:
        db.rollback()
        print(f"admin_update_user error: {e}")
        return 0