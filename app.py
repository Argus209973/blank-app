import streamlit as st
import datetime

st.set_page_config(
    page_title="數位點餐與結帳管理系統",
    page_icon="🍽️",
    layout="wide",
)

# 餐點資料（包含分類、價格、示意圖、介紹、客製化選項）
MENU_ITEMS = [
    {"id": 1, "name": "經典咖哩雞排飯", "category": "主餐", "price": 135, "icon": "🍛",
     "desc": "酥脆雞排搭配濃郁微辣咖哩醬、白飯與時蔬。",
     "sweetness": ["不適用"], "ice": ["不適用"], "addons": ["無", "加蛋 (+15元)", "加起司 (+20元)"]},
    {"id": 2, "name": "炙燒豬五花丼", "category": "主餐", "price": 145, "icon": "🥩",
     "desc": "秘製醬汁炙燒豬五花，香氣十足，附半熟蛋。",
     "sweetness": ["不適用"], "ice": ["不適用"], "addons": ["無", "加蛋 (+15元)", "肉量加倍 (+45元)"]},
    {"id": 3, "name": "黃金脆薯", "category": "炸物", "price": 55, "icon": "🍟",
     "desc": "外酥內綿密的美式脆薯，現點現炸。",
     "sweetness": ["不適用"], "ice": ["不適用"], "addons": ["無", "加起司粉 (+10元)"]},
    {"id": 4, "name": "香酥雞米花", "category": "炸物", "price": 65, "icon": "🍗",
     "desc": "一口大小多汁雞塊，撒上椒鹽提味。",
     "sweetness": ["不適用"], "ice": ["不適用"], "addons": ["無", "加辣粉 (+0元)"]},
    {"id": 5, "name": "四季春青茶", "category": "飲料", "price": 35, "icon": "🧋",
     "desc": "茶香清雅回甘，適合搭配炸物與主餐。",
     "sweetness": ["正常糖", "少糖", "半糖", "微糖", "無糖"],
     "ice": ["正常冰", "少冰", "微冰", "去冰"], "addons": ["無", "加珍珠 (+10元)", "加椰果 (+10元)"]},
    {"id": 6, "name": "黑糖鮮奶茶", "category": "飲料", "price": 60, "icon": "🥛",
     "desc": "香醇鮮奶融合手工黑糖，口感滑順。",
     "sweetness": ["正常糖", "少糖", "半糖", "微糖"],
     "ice": ["正常冰", "少冰", "微冰", "去冰"], "addons": ["無", "加珍珠 (+10元)"]},
    {"id": 7, "name": "巴斯克乳酪蛋糕", "category": "甜點", "price": 85, "icon": "🍰",
     "desc": "表面焦香、內部綿密濃郁的起司蛋糕。",
     "sweetness": ["微甜"], "ice": ["不適用"], "addons": ["無"]},
]

# 優惠碼設定：(折扣類型, 數值, 說明)
COUPONS = {
    "SAVE10": ("percent", 0.9, "享 9 折優惠"),
    "VIP50": ("amount", 50, "現折 50 元"),
}
ORDER_STATUSES = ["已接單", "製作中", "已完成"]
CATEGORIES = ["全部", "主餐", "炸物", "飲料", "甜點"]


def init_state():
    defaults = {
        "cart": [],
        "cart_uid_seq": 1,
        "orders": {},
        "order_seq": 1,
        "applied_coupon": None,
        "coupon_input": "",
        "selected_category": "全部",
        "selected_item_id": 1,
        "dining_type": "內用",
        "order_search": "",
        "notice": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def parse_addon_price(addon_str):
    if "(+" in addon_str and "元)" in addon_str:
        try:
            return int(addon_str.split("(+")[1].split("元)")[0])
        except ValueError:
            return 0
    return 0


def format_custom_text(entry):
    parts = []
    if entry["sweet"] != "不適用":
        parts.append(entry["sweet"])
    if entry["ice"] != "不適用":
        parts.append(entry["ice"])
    if entry["addon"] != "無":
        parts.append(entry["addon"])
    if entry["note"]:
        parts.append(f"備註:{entry['note']}")
    return " / ".join(parts) if parts else "標準"


def calculate_totals():
    subtotal = sum(c["unit_price"] * c["qty"] for c in st.session_state.cart)
    discount = 0
    coupon = st.session_state.applied_coupon
    if coupon and subtotal > 0:
        _, c_type, c_val, _ = coupon
        if c_type == "percent":
            discount = int(round(subtotal * (1 - c_val)))
        elif c_type == "amount":
            discount = min(subtotal, c_val)
    return subtotal, discount, max(0, subtotal - discount)


def add_to_cart(item, sweet, ice, addon, note):
    unit_price = item["price"] + parse_addon_price(addon)
    for entry in st.session_state.cart:
        if (entry["item"]["id"] == item["id"] and entry["sweet"] == sweet
                and entry["ice"] == ice and entry["addon"] == addon and entry["note"] == note):
            entry["qty"] += 1
            return
    st.session_state.cart.append({
        "uid": st.session_state.cart_uid_seq, "item": item, "sweet": sweet,
        "ice": ice, "addon": addon, "note": note, "qty": 1, "unit_price": unit_price,
    })
    st.session_state.cart_uid_seq += 1


def apply_coupon():
    code = st.session_state.coupon_input.strip().upper()
    if not code:
        st.session_state.applied_coupon = None
        st.session_state.notice = "已取消優惠碼"
    elif code in COUPONS:
        c_type, c_val, desc = COUPONS[code]
        st.session_state.applied_coupon = (code, c_type, c_val, desc)
        st.session_state.notice = f"已套用 {code}：{desc}"
    else:
        st.session_state.applied_coupon = None
        st.session_state.notice = "無效的優惠碼，請嘗試 SAVE10 或 VIP50。"


def checkout():
    if not st.session_state.cart:
        st.session_state.notice = "購物車為空，請先加入餐點再結帳。"
        return
    _, _, final_total = calculate_totals()
    now = datetime.datetime.now()
    order_id = f"ORD{now.strftime('%m%d')}-{st.session_state.order_seq:03d}"
    st.session_state.order_seq += 1
    st.session_state.orders[order_id] = {
        "order_id": order_id,
        "time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "dining": st.session_state.dining_type,
        "items_text": "；".join(
            f"{c['item']['name']}x{c['qty']}[{format_custom_text(c)}]" for c in st.session_state.cart
        ),
        "items": [dict(c) for c in st.session_state.cart],
        "total": final_total,
        "status": "已接單",
    }
    st.session_state.notice = f"模擬付款完成！您的訂單編號為：{order_id}"
    st.session_state.cart = []
    st.session_state.applied_coupon = None
    st.session_state.coupon_input = ""


init_state()

st.title("🍽️ 數位點餐與結帳管理系統")
st.caption("顧客點餐、客製化、購物車結帳，以及店家訂單管理")

tab_order, tab_history = st.tabs(["🍽️ 顧客點餐與結帳", "📋 歷史訂單與接單狀態"])

with tab_order:
    left, middle, right = st.columns([1.05, 1.05, 1.35], gap="large")

    with left:
        st.subheader("1. 餐點分類與菜單")
        st.session_state.selected_category = st.radio(
            "餐點分類", CATEGORIES, horizontal=True,
            index=CATEGORIES.index(st.session_state.selected_category),
            label_visibility="collapsed",
        )
        filtered_items = MENU_ITEMS if st.session_state.selected_category == "全部" else [
            item for item in MENU_ITEMS if item["category"] == st.session_state.selected_category
        ]
        for item in filtered_items:
            with st.container(border=True):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"**{item['icon']} {item['name']}**")
                    st.caption(f"{item['category']}｜{item['desc']}")
                    st.write(f"**${item['price']}**")
                with col_b:
                    if st.button("選擇", key=f"choose_{item['id']}", use_container_width=True):
                        st.session_state.selected_item_id = item["id"]
                        st.rerun()

    selected_item = next((m for m in MENU_ITEMS if m["id"] == st.session_state.selected_item_id), MENU_ITEMS[0])
    with middle:
        st.subheader("2. 餐點詳情與客製化")
        st.markdown(f"<div style='text-align:center;font-size:56px'>{selected_item['icon']}</div>", unsafe_allow_html=True)
        st.markdown(f"### {selected_item['name']}")
        st.write(f"單價：**${selected_item['price']}**")
        st.write(selected_item["desc"])
        with st.form("customize_form", clear_on_submit=True):
            sweet = st.selectbox("甜度", selected_item["sweetness"])
            ice = st.selectbox("冰塊", selected_item["ice"])
            addon = st.selectbox("加料", selected_item["addons"])
            note = st.text_input("特殊備註（例：不要香菜）")
            submitted = st.form_submit_button("➕ 加入購物車", use_container_width=True)
            if submitted:
                add_to_cart(selected_item, sweet, ice, addon, note.strip())
                st.success(f"已加入購物車：{selected_item['name']}")
                st.rerun()

    with right:
        st.subheader("3. 購物車與結帳")
        if not st.session_state.cart:
            st.info("購物車目前沒有餐點。")
        else:
            for entry in list(st.session_state.cart):
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.markdown(f"**{entry['item']['icon']} {entry['item']['name']}**")
                        st.caption(format_custom_text(entry))
                        st.write(f"${entry['unit_price']} × {entry['qty']} = **${entry['unit_price'] * entry['qty']}**")
                    with c2:
                        st.write(f"數量：{entry['qty']}")
                        b1, b2 = st.columns(2)
                        if b1.button("＋1", key=f"plus_{entry['uid']}", use_container_width=True):
                            entry["qty"] += 1
                            st.rerun()
                        if b2.button("－1", key=f"minus_{entry['uid']}", use_container_width=True):
                            entry["qty"] -= 1
                            if entry["qty"] <= 0:
                                st.session_state.cart.remove(entry)
                            st.rerun()
                        if st.button("刪除", key=f"delete_{entry['uid']}", use_container_width=True):
                            st.session_state.cart.remove(entry)
                            st.rerun()

        st.markdown("**優惠碼**")
        coupon_col1, coupon_col2 = st.columns([2, 1])
        with coupon_col1:
            st.text_input("輸入優惠碼", key="coupon_input", label_visibility="collapsed", placeholder="輸入優惠碼")
        with coupon_col2:
            if st.button("套用", use_container_width=True):
                apply_coupon()
                st.rerun()
        st.caption("可用優惠碼：SAVE10（9 折）、VIP50（折 50 元）")
        if st.session_state.applied_coupon:
            st.success(f"已套用 {st.session_state.applied_coupon[0]}：{st.session_state.applied_coupon[3]}")
        elif st.session_state.notice == "無效的優惠碼，請嘗試 SAVE10 或 VIP50。":
            st.error(st.session_state.notice)

        st.markdown("**取餐方式**")
        st.radio("取餐方式", ["內用", "外帶"], key="dining_type", horizontal=True, label_visibility="collapsed")
        subtotal, discount, final_total = calculate_totals()
        st.divider()
        st.write(f"小計：${subtotal}")
        st.write(f"折扣：-${discount}")
        st.markdown(f"## 應付總金額：${final_total}")
        if st.button("💳 確認結帳並模擬付款", type="primary", use_container_width=True):
            checkout()
            st.rerun()

    if st.session_state.notice:
        st.info(st.session_state.notice)

with tab_history:
    st.subheader("歷史訂單與接單狀態")
    search_col, reset_col = st.columns([3, 1])
    with search_col:
        st.text_input("查詢訂單編號或餐點名稱", key="order_search")
    with reset_col:
        if st.button("顯示全部", use_container_width=True):
            st.session_state.order_search = ""
            st.rerun()

    keyword = st.session_state.order_search.strip().upper()
    orders = list(reversed(list(st.session_state.orders.values())))
    if keyword:
        orders = [o for o in orders if keyword in o["order_id"].upper() or keyword in o["items_text"].upper()]

    if not orders:
        st.info("目前沒有符合條件的訂單。")
    else:
        for order in orders:
            with st.container(border=True):
                col_info, col_status, col_action = st.columns([3, 1.2, 1.3])
                with col_info:
                    st.markdown(f"**訂單編號：{order['order_id']}**")
                    st.caption(f"下單時間：{order['time']}｜取餐方式：{order['dining']}")
                    st.write(order["items_text"])
                    st.write(f"實付金額：**${order['total']}**")
                with col_status:
                    st.metric("準備狀態", order["status"])
                with col_action:
                    if st.button("切換訂單狀態", key=f"status_{order['order_id']}", use_container_width=True):
                        current = ORDER_STATUSES.index(order["status"])
                        order["status"] = ORDER_STATUSES[(current + 1) % len(ORDER_STATUSES)]
                        st.rerun()

st.divider()
st.caption("提醒：此版本為示範用模擬點餐系統。重新啟動或休眠雲端應用程式後，記憶體中的訂單資料可能會重置；尚未串接真實金流或永久資料庫。")
