-- =====================================================================
-- Sabores Royal — Aviso al celu cuando cambia un precio en StarPOS
-- =====================================================================
-- Cada vez que la PC del local (sincronizador cada 15 min) manda un precio
-- NUEVO de StarPOS y ese producto en la App tiene otro precio, llega una
-- notificación push por ntfy (el mismo canal que los pedidos nuevos):
--   "Cambiaron 3 precios en StarPOS — Mantecol 111 g: App $3.100,00 -> PC $3.250,00 ..."
-- Tocándola se abre el admin directo en Precios PC vs App > Para cambiar.
--
-- No avisa: los que marcaste "No es el mismo", ni si la App ya tiene ese
-- precio. Si el aviso falla por lo que sea, la sincronización sigue igual.
--
-- Aditivo, seguro de correr más de una vez.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pg_net;

-- 3.250,5 -> '3.250,50'
CREATE OR REPLACE FUNCTION sr_plata(n numeric) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
  SELECT '$' || translate(to_char(round(coalesce(n,0), 2), 'FM999,999,999,990.00'), ',.', '.,');
$$;

CREATE OR REPLACE FUNCTION avisar_cambios_precio_pc()
RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp
AS $$
DECLARE
  v_n     int;
  v_lista text;
BEGIN
  SELECT count(*),
         string_agg(linea, E'\n' ORDER BY nombre) FILTER (WHERE rn <= 6)
    INTO v_n, v_lista
  FROM (
    SELECT c.nombre,
           row_number() OVER (ORDER BY c.nombre) AS rn,
           c.nombre || ': App ' || sr_plata(c.app) || ' -> PC ' || sr_plata(c.ahora) AS linea
    FROM (
      SELECT p.name AS nombre, n.precio AS ahora,
             CASE WHEN n.via = 'caja' THEN p.price * NULLIF(p.display_qty, 0)
                  WHEN p.sell_by_weight THEN p.price_per_kg
                  ELSE p.price END AS app
      FROM nuevos n
      JOIN viejos o   ON o.starpos_id = n.starpos_id
      JOIN products p ON p.id = n.product_id
      WHERE n.precio IS DISTINCT FROM o.precio
        AND NOT n.ignorado
    ) c
    WHERE c.app IS NULL OR abs(c.app - c.ahora) >= 0.01
  ) x;

  IF coalesce(v_n, 0) = 0 THEN RETURN NULL; END IF;

  PERFORM net.http_post(
    url := 'https://ntfy.sh',
    body := jsonb_build_object(
      'topic',    'sabores-royal-pedidos-13f559350aa4',
      'title',    CASE WHEN v_n = 1 THEN 'Cambió 1 precio en StarPOS' ELSE 'Cambiaron ' || v_n || ' precios en StarPOS' END,
      'message',  v_lista || CASE WHEN v_n > 6 THEN E'\ny ' || (v_n - 6) || ' más...' ELSE '' END
                  || E'\nTocá para pasarlos a la App.',
      'priority', 4,
      'tags',     jsonb_build_array('label'),
      'click',    'https://sabores-royal.vercel.app/?mode=admin&tab=preciospc'
    )
  );
  RETURN NULL;
EXCEPTION WHEN OTHERS THEN
  RETURN NULL;   -- nunca frenar la sincronización por un aviso
END;
$$;

DROP TRIGGER IF EXISTS trg_avisar_cambios_precio_pc ON starpos_precios;
CREATE TRIGGER trg_avisar_cambios_precio_pc
  AFTER UPDATE ON starpos_precios
  REFERENCING OLD TABLE AS viejos NEW TABLE AS nuevos
  FOR EACH STATEMENT EXECUTE FUNCTION avisar_cambios_precio_pc();
