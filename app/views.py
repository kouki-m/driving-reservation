from django.shortcuts import render, redirect
import psycopg2

def index(request):
    # todo_items = TodoItem.objects.all()
    # return render(request, 'app/index.html', {'todo_items': todo_items})
    return render(request, 'index.html')

def delete_page(request):
    conn = psycopg2.connect(host='c67okggoj39697.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com',
						user='ucph2dsq9c7ns0',
						password='p6d90036854fa75795f753b54f3ed2e3298b8affa2a49bcb14dddaafbfbf12941',
						database='da8sm4iu7tah7i')
    cur = conn.cursor()
    cur.execute('SELECT * FROM reserve_date order by id')
    items = []
    for row in cur:
        items.append(row)
    items.sort(key=lambda x: (x[1], x[2], x[3]))
    return render(request, 'delete.html', {'items': items})

def add_item(request):
    if request.method == 'POST':
        inserts = []
        periods = request.POST.getlist('option[]')
        for period in periods:
            inserts.append((int(request.POST['month']), int(request.POST['day']), int(period)))
        conn = psycopg2.connect(host='c67okggoj39697.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com',
                                user='ucph2dsq9c7ns0',
                                password='p6d90036854fa75795f753b54f3ed2e3298b8affa2a49bcb14dddaafbfbf12941',
                                database='da8sm4iu7tah7i')
        cur = conn.cursor()
        cur.executemany('INSERT INTO reserve_date (month, day, period) values(%s, %s, %s)', inserts)
        conn.commit()
        conn.close()
    return redirect('index')

def delete_item(request):
    if request.method == 'POST':
        conn = psycopg2.connect(host='c67okggoj39697.cluster-czrs8kj4isg7.us-east-1.rds.amazonaws.com',
                                user='ucph2dsq9c7ns0',
                                password='p6d90036854fa75795f753b54f3ed2e3298b8affa2a49bcb14dddaafbfbf12941',
                                database='da8sm4iu7tah7i')
        cur = conn.cursor()
        ids = request.POST.getlist('option[]')
        for item_id in ids:
            cur.execute(f'DELETE FROM reserve_date WHERE id = {item_id}')
        conn.commit()
        conn.close()
    return redirect('delete_page')
